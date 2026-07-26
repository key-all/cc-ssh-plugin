# =============================================================================
# CC SSH Plugin - Configuration Manager (config.py)
# =============================================================================
# 配置持久化模块
#
# 负责将连接配置和跳板机配置加密后存储到 QwenPaw 工作目录。
#
# 存储结构:
#   <work_dir>/.qwenpaw/cc_ssh/
#     ├── connections.json    # 连接配置列表（密码/口令已加密）
#     └── jump_hosts.json     # 跳板机配置列表（密码/口令已加密）
#
# 安全机制:
#   - 使用 PBKDF2-SHA256 派生 256 位 AES 密钥
#   - 使用 Fernet (AES-128-CBC + HMAC) 加密敏感字段
#   - 密码和私钥口令在存储时加密，列出时仅返回 has_password 标记
#   - 仅在获取单个配置详情时解密敏感字段
#
# 注意: 当前使用固定盐值派生密钥，生产环境应考虑使用
#       OS 密钥链或硬件安全模块存储主密钥。
# =============================================================================

import os
import json
import base64
from pathlib import Path
from typing import Dict, Any, List, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class ConfigManager:
    """
    配置管理器：加密存储连接配置和跳板机配置

    使用示例:
        cm = ConfigManager()

        # 保存连接配置
        cm.save_connection({"name": "Server1", "host": "10.0.0.1", "password": "secret"})

        # 列出所有连接（不含密码原文）
        configs = cm.list_configs()

        # 获取单个连接详情（含解密后的密码）
        conn = cm.get_connection(config_id)

        # 保存跳板机
        cm.save_jump_host({"name": "Bastion", "host": "gw.example.com"})
    """

    def __init__(self, work_dir: str = None):
        """
        初始化配置管理器

        Args:
            work_dir: QwenPaw 工作目录路径。默认为项目根目录下的 .qwenpaw/
        """
        if work_dir is None:
            work_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".qwenpaw")
        self._config_dir = Path(work_dir) / "cc_ssh"
        self._config_dir.mkdir(parents=True, exist_ok=True)
        self._config_file = self._config_dir / "connections.json"
        self._jump_hosts_file = self._config_dir / "jump_hosts.json"
        self._cipher = self._init_cipher()
        self._ensure_config_files()

    # =========================================================================
    # 加密/解密
    # =========================================================================

    def _init_cipher(self) -> Optional[Fernet]:
        """
        初始化 Fernet 加密器

        使用 PBKDF2-SHA256 从内部密钥派生 256 位 AES 密钥。
        盐值固定，保证同一设备上多次启动使用相同的加密密钥。

        Returns:
            Fernet 加密器实例，用于加密和解密敏感数据
        """
        key_file = self._config_dir / ".key"
        # 注意: 生产环境应使用更安全的密钥管理方式（如 OS 密钥链）
        salt = b'cc_ssh_qwenpaw_salt_2024'
        password = b'cc_ssh_internal_encryption_key'

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )

        key = base64.urlsafe_b64encode(kdf.derive(password))
        return Fernet(key)

    def _encrypt(self, value: str) -> str:
        """
        加密敏感字段

        Args:
            value: 明文密码或口令

        Returns:
            加密后的 base64 字符串；空值返回空字符串
        """
        if not value or not self._cipher:
            return ""
        return self._cipher.encrypt(value.encode()).decode()

    def _decrypt(self, value: str) -> str:
        """
        解密敏感字段

        Args:
            value: 加密后的 base64 字符串

        Returns:
            解密后的明文；解密失败返回空字符串
        """
        if not value or not self._cipher:
            return ""
        try:
            return self._cipher.decrypt(value.encode()).decode()
        except Exception:
            return ""

    # =========================================================================
    # 文件 I/O
    # =========================================================================

    def _ensure_config_files(self):
        """确保配置文件存在，不存在则创建空的 JSON 数组"""
        if not self._config_file.exists():
            self._save_json(self._config_file, {"connections": []})
        if not self._jump_hosts_file.exists():
            self._save_json(self._jump_hosts_file, {"jump_hosts": []})

    def _save_json(self, path: Path, data: dict):
        """保存 JSON 数据到文件（UTF-8 编码，缩进格式化）"""
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _load_json(self, path: Path) -> dict:
        """从文件加载 JSON 数据"""
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    # =========================================================================
    # 连接配置管理
    # =========================================================================

    def save_connection(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        保存或更新连接配置

        如果 config 包含 id 字段，则更新已有配置；否则创建新配置。
        更新时，如果密码/口令字段为空，则保留原值（支持"留空表示不修改"）。

        配置字段:
          name (必填)         - 配置名称
          host (必填)         - 目标主机地址
          port (默认 22)      - SSH 端口
          username (默认 root) - 登录用户名
          password            - 登录密码（加密存储）
          key_path            - SSH 私钥文件路径
          key_passphrase      - 私钥口令（加密存储）
          jump_host_id        - 关联的跳板机 ID（可为空）
          working_dir (默认 ~) - 默认远程工作目录

        Args:
            config: 连接配置字典

        Returns:
            {"success": True, "message": "...", "id": "..."}
        """
        connections = self._load_json(self._config_file).get("connections", [])

        # 加密敏感字段
        if config.get("password"):
            config["password"] = self._encrypt(config["password"])
        if config.get("key_passphrase"):
            config["key_passphrase"] = self._encrypt(config["key_passphrase"])

        # 生成唯一 ID
        if "id" not in config:
            config["id"] = self._generate_id()
            config["created_at"] = __import__("time").strftime("%Y-%m-%d %H:%M:%S")
            connections.append(config)
        else:
            # 更新已有配置：空密码/口令字段保留原值
            for i, conn in enumerate(connections):
                if conn.get("id") == config["id"]:
                    config["updated_at"] = __import__("time").strftime("%Y-%m-%d %H:%M:%S")
                    if not config.get("password"):
                        config["password"] = conn.get("password", "")
                    if not config.get("key_passphrase"):
                        config["key_passphrase"] = conn.get("key_passphrase", "")
                    connections[i] = config
                    break
            else:
                config["id"] = self._generate_id()
                config["created_at"] = __import__("time").strftime("%Y-%m-%d %H:%M:%S")
                connections.append(config)

        self._save_json(self._config_file, {"connections": connections})
        return {"success": True, "message": "Configuration saved", "id": config["id"]}

    def delete_connection(self, config_id: str) -> Dict[str, Any]:
        """
        删除连接配置

        Args:
            config_id: 要删除的配置 ID

        Returns:
            {"success": True, "message": "Configuration deleted"}
        """
        data = self._load_json(self._config_file)
        connections = data.get("connections", [])
        data["connections"] = [c for c in connections if c.get("id") != config_id]
        self._save_json(self._config_file, data)
        return {"success": True, "message": "Configuration deleted"}

    def get_connection(self, config_id: str) -> Optional[Dict[str, Any]]:
        """
        获取单个连接配置（含解密后的敏感字段）

        Args:
            config_id: 配置 ID

        Returns:
            解密后的配置字典；未找到返回 None
        """
        connections = self._load_json(self._config_file).get("connections", [])
        for conn in connections:
            if conn.get("id") == config_id:
                return self._decrypt_config(conn)
        return None

    def get_connection_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """
        按名称获取连接配置（含解密后的敏感字段）

        Args:
            name: 配置名称

        Returns:
            解密后的配置字典；未找到返回 None
        """
        connections = self._load_json(self._config_file).get("connections", [])
        for conn in connections:
            if conn.get("name") == name:
                return self._decrypt_config(conn)
        return None

    def list_configs(self) -> List[Dict[str, Any]]:
        """
        列出所有连接配置（不含密码原文，仅返回 has_password 标记）

        Returns:
            配置列表，每项包含:
              id, name, host, port, username,
              has_password (bool), has_key (bool), key_path,
              has_key_passphrase (bool), jump_host_id,
              working_dir, created_at, updated_at
        """
        connections = self._load_json(self._config_file).get("connections", [])
        result = []
        for conn in connections:
            safe = {
                "id": conn.get("id"),
                "name": conn.get("name"),
                "host": conn.get("host"),
                "port": conn.get("port", 22),
                "username": conn.get("username", "root"),
                "has_password": bool(conn.get("password")),
                "has_key": bool(conn.get("key_path")),
                "key_path": conn.get("key_path", ""),
                "has_key_passphrase": bool(conn.get("key_passphrase")),
                "jump_host_id": conn.get("jump_host_id"),
                "working_dir": conn.get("working_dir", "~"),
                "created_at": conn.get("created_at"),
                "updated_at": conn.get("updated_at"),
            }
            result.append(safe)
        return result

    def _decrypt_config(self, conn: Dict[str, Any]) -> Dict[str, Any]:
        """解密配置中的敏感字段（password, key_passphrase）"""
        decrypted = dict(conn)
        if conn.get("password"):
            decrypted["password"] = self._decrypt(conn["password"])
        if conn.get("key_passphrase"):
            decrypted["key_passphrase"] = self._decrypt(conn["key_passphrase"])
        return decrypted

    def _generate_id(self) -> str:
        """生成 8 位唯一 ID"""
        import uuid
        return str(uuid.uuid4())[:8]

    # =========================================================================
    # 跳板机配置管理
    # =========================================================================

    def save_jump_host(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        保存或更新跳板机配置

        与 save_connection 逻辑相同，但存储在 jump_hosts.json 中。

        配置字段:
          name (必填)         - 跳板机名称
          host (必填)         - 跳板机地址
          port (默认 22)      - SSH 端口
          username (默认 root) - 登录用户名
          password            - 登录密码（加密存储）
          key_path            - SSH 私钥路径
          key_passphrase      - 私钥口令（加密存储）

        Args:
            config: 跳板机配置字典

        Returns:
            {"success": True, "message": "...", "id": "..."}
        """
        jump_hosts = self._load_json(self._jump_hosts_file).get("jump_hosts", [])

        if config.get("password"):
            config["password"] = self._encrypt(config["password"])
        if config.get("key_passphrase"):
            config["key_passphrase"] = self._encrypt(config["key_passphrase"])

        if "id" not in config:
            config["id"] = self._generate_id()
            config["created_at"] = __import__("time").strftime("%Y-%m-%d %H:%M:%S")
            jump_hosts.append(config)
        else:
            for i, jh in enumerate(jump_hosts):
                if jh.get("id") == config["id"]:
                    if not config.get("password"):
                        config["password"] = jh.get("password", "")
                    if not config.get("key_passphrase"):
                        config["key_passphrase"] = jh.get("key_passphrase", "")
                    config["updated_at"] = __import__("time").strftime("%Y-%m-%d %H:%M:%S")
                    jump_hosts[i] = config
                    break
            else:
                config["id"] = self._generate_id()
                config["created_at"] = __import__("time").strftime("%Y-%m-%d %H:%M:%S")
                jump_hosts.append(config)

        self._save_json(self._jump_hosts_file, {"jump_hosts": jump_hosts})
        return {"success": True, "message": "Jump host saved", "id": config["id"]}

    def delete_jump_host(self, jump_id: str) -> Dict[str, Any]:
        """
        删除跳板机配置

        Args:
            jump_id: 跳板机配置 ID

        Returns:
            {"success": True, "message": "Jump host deleted"}
        """
        data = self._load_json(self._jump_hosts_file)
        jump_hosts = data.get("jump_hosts", [])
        data["jump_hosts"] = [j for j in jump_hosts if j.get("id") != jump_id]
        self._save_json(self._jump_hosts_file, data)
        return {"success": True, "message": "Jump host deleted"}

    def get_jump_host(self, jump_id: str) -> Optional[Dict[str, Any]]:
        """
        获取跳板机配置（含解密后的敏感字段）

        Args:
            jump_id: 跳板机配置 ID

        Returns:
            解密后的配置字典；未找到返回 None
        """
        jump_hosts = self._load_json(self._jump_hosts_file).get("jump_hosts", [])
        for jh in jump_hosts:
            if jh.get("id") == jump_id:
                return self._decrypt_config(jh)
        return None

    def list_jump_hosts(self) -> List[Dict[str, Any]]:
        """
        列出所有跳板机配置（不含密码原文）

        Returns:
            跳板机列表，每项包含:
              id, name, host, port, username,
              has_password (bool), has_key (bool),
              has_key_passphrase (bool), created_at, updated_at
        """
        jump_hosts = self._load_json(self._jump_hosts_file).get("jump_hosts", [])
        result = []
        for jh in jump_hosts:
            safe = {
                "id": jh.get("id"),
                "name": jh.get("name"),
                "host": jh.get("host"),
                "port": jh.get("port", 22),
                "username": jh.get("username", "root"),
                "has_password": bool(jh.get("password")),
                "has_key": bool(jh.get("key_path")),
                "has_key_passphrase": bool(jh.get("key_passphrase")),
                "created_at": jh.get("created_at"),
                "updated_at": jh.get("updated_at"),
            }
            result.append(safe)
        return result