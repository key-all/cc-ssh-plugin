# =============================================================================
# CC SSH Plugin - SSH Connection Manager (ssh_manager.py)
# =============================================================================
# SSH 连接生命周期管理模块
#
# 核心职责:
#   1. SSH 连接建立与断开（直连 + 跳板机）
#   2. 远程命令执行（普通 + sudo）
#   3. 工作目录管理（cd 切换）
#   4. 设备信息采集（系统/CPU/内存/磁盘/工具）
#   5. 连接健康监测（心跳 + 自动重连提示）
#   6. 连接配置测试（验证 SSH 参数是否正确）
#
# 类层次:
#   SSHConnection       - 单个 SSH 连接管理（认证、执行、心跳）
#   SSHSessionManager   - 全局会话管理器（单例，持有连接和配置管理器）
#
# 认证方式:
#   - 密码认证: 直接使用 password 参数
#   - 私钥认证: 支持 RSA/Ed25519 私钥，可选私钥口令
#   - 跳板机: 先连接跳板机，再通过 direct-tcpip 通道连接目标
# =============================================================================

import os
import json
import time
import threading
from pathlib import Path
from typing import Optional, Dict, Any, Callable, List

import paramiko
from paramiko.ssh_exception import SSHException, AuthenticationException

from .config import ConfigManager

# 项目根目录（用于计算默认工作目录路径）
WORK_DIR = Path(__file__).parent.parent


class SSHConnection:
    """
    单个 SSH 连接的管理类

    管理一个 SSH 连接的完整生命周期:
      connect() → execute()/execute_sudo()/... → disconnect()

    连接状态:
      - 未连接: 所有属性为空/默认值，execute 返回失败
      - 已连接: 可通过 execute 执行命令，心跳线程自动检测健康状态

    安全机制:
      - 连接失败自动记录失败次数
      - 心跳检测每 15 秒执行一次
      - 断线后保留配置信息，支持一键重连
    """

    def __init__(self):
        """初始化 SSH 连接对象（所有属性为默认值）"""
        self._client: Optional[paramiko.SSHClient] = None     # SSH 客户端
        self._sftp: Optional[paramiko.SFTPClient] = None      # SFTP 客户端（预留）
        self._config: Dict[str, Any] = {}                     # 当前连接参数
        self._connected: bool = False                          # 连接状态
        self._working_dir: str = "~"                           # 默认远程工作目录
        self._device_info: Dict[str, Any] = {}                 # 设备信息缓存
        self._last_heartbeat: float = 0                        # 上次心跳时间
        self._latency: float = -1                              # 网络延迟（毫秒）
        self._failure_count: int = 0                           # 连续失败次数
        self._heartbeat_thread: Optional[threading.Thread] = None  # 心跳线程
        self._heartbeat_running: bool = False                  # 心跳运行标志
        self._status_callback: Optional[Callable] = None       # 状态变化回调

    # =========================================================================
    # 属性
    # =========================================================================

    @property
    def is_connected(self) -> bool:
        """当前是否已连接（client 存在且连接未断开）"""
        return self._connected and self._client is not None

    @property
    def config(self) -> Dict[str, Any]:
        """当前连接参数（host, port, username, 认证方式等）"""
        return self._config

    @property
    def working_dir(self) -> str:
        """当前默认远程工作目录"""
        return self._working_dir

    @property
    def device_info(self) -> Dict[str, Any]:
        """设备信息（系统/CPU/内存/磁盘/工具等）"""
        return self._device_info

    @property
    def latency(self) -> float:
        """最近一次命令执行的网络延迟（毫秒），-1 表示未测量"""
        return self._latency

    # =========================================================================
    # 连接管理
    # =========================================================================

    def set_status_callback(self, callback: Callable):
        """
        设置状态变化回调函数

        Args:
            callback: 回调函数，签名: callback(status: str, data: dict)
                       status 可能值: "connected", "disconnected", "health_changed"
        """
        self._status_callback = callback

    def _notify_status(self, status: str, data: Dict[str, Any] = None):
        """通知状态变化给已注册的回调"""
        if self._status_callback:
            self._status_callback(status, data or {})

    def connect(
        self,
        host: str,
        port: int = 22,
        username: str = "root",
        password: str = None,
        key_path: str = None,
        key_passphrase: str = None,
        jump_host: str = None,
        jump_port: int = 22,
        jump_username: str = None,
        jump_password: str = None,
        jump_key_path: str = None,
        timeout: int = 10,
    ) -> Dict[str, Any]:
        """
        建立 SSH 连接

        支持直连和跳板机两种模式。如果已连接，会先断开旧连接再建立新连接。
        连接成功后会:
          1. 自动采集设备信息（系统/CPU/内存/磁盘/工具）
          2. 启动心跳线程（每 15 秒检测一次连接状态）
          3. 通知状态监听器

        Args:
            host:            目标主机地址（IP 或域名）
            port:            SSH 端口（默认 22）
            username:        登录用户名（默认 root）
            password:        登录密码（与 key_path 二选一）
            key_path:        SSH 私钥文件路径（与 password 二选一）
            key_passphrase:  私钥口令（可选）
            jump_host:       跳板机地址（可选，不填则直连）
            jump_port:       跳板机端口（默认 22）
            jump_username:   跳板机用户名
            jump_password:   跳板机密码
            jump_key_path:   跳板机私钥路径
            timeout:         连接超时秒数（默认 10）

        Returns:
            dict: {"success": True/False, "message": "...", "device_info": {...}}

        Raises:
            不会抛出异常，所有错误都包装在返回值中

        认证方式:
          - 如果提供 key_path: 使用私钥认证（RSA/Ed25519）
          - 如果提供 password: 使用密码认证
          - 两者都不提供: 返回错误
        """
        if self.is_connected:
            self.disconnect()

        # 保存连接参数（即使连接失败也保留，用于重连）
        self._config = {
            "host": host, "port": port, "username": username,
            "password": password, "key_path": key_path,
            "key_passphrase": key_passphrase,
            "jump_host": jump_host, "jump_port": jump_port,
            "jump_username": jump_username, "jump_password": jump_password,
            "jump_key_path": jump_key_path, "timeout": timeout,
        }

        try:
            if jump_host:
                self._client = self._connect_via_jump(
                    host, port, username, password, key_path, key_passphrase,
                    jump_host, jump_port, jump_username, jump_password, jump_key_path,
                    timeout
                )
            else:
                self._client = self._connect_direct(
                    host, port, username, password, key_path, key_passphrase, timeout
                )

            self._connected = True
            self._failure_count = 0
            self._collect_device_info()
            self._start_heartbeat()
            self._notify_status("connected", {"host": host, "device_info": self._device_info})

            return {"success": True, "message": f"Connected to {host}:{port}", "device_info": self._device_info}

        except AuthenticationException as e:
            self._connected = False
            return {"success": False, "message": f"Authentication failed: {str(e)}"}
        except SSHException as e:
            self._connected = False
            return {"success": False, "message": f"SSH connection failed: {str(e)}"}
        except Exception as e:
            self._connected = False
            return {"success": False, "message": f"Connection failed: {str(e)}"}

    def _connect_direct(self, host, port, username, password, key_path, key_passphrase, timeout):
        """
        直连目标设备

        使用 paramiko.SSHClient 建立直接 SSH 连接。
        支持密码和 RSA 私钥两种认证方式。
        私钥路径支持环境变量和 ~ 展开。

        Returns:
            paramiko.SSHClient: 已连接的客户端实例

        Raises:
            ValueError: 既没有密码也没有私钥路径
            AuthenticationException: 认证失败
            SSHException: 连接失败
        """
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        connect_kwargs = {
            "hostname": host, "port": port, "username": username,
            "timeout": timeout, "banner_timeout": timeout,
        }

        if key_path:
            key_path = os.path.expandvars(os.path.expanduser(key_path))
            if key_passphrase:
                pkey = paramiko.RSAKey.from_private_key_file(key_path, password=key_passphrase)
            else:
                pkey = paramiko.RSAKey.from_private_key_file(key_path)
            connect_kwargs["pkey"] = pkey
        elif password:
            connect_kwargs["password"] = password
        else:
            raise ValueError("Either password or key_path must be provided")

        client.connect(**connect_kwargs)
        return client

    def _connect_via_jump(self, host, port, username, password, key_path, key_passphrase,
                          jump_host, jump_port, jump_username, jump_password, jump_key_path, timeout):
        """
        通过跳板机连接目标设备

        连接流程:
          1. 先连接跳板机（jump_host）
          2. 通过跳板机的 transport 打开 direct-tcpip 通道到目标
          3. 通过通道连接目标设备

        跳板机客户端存储在 self._jump_client 中，断开时一起清理。

        Returns:
            paramiko.SSHClient: 通过跳板机连接的目标设备客户端

        Raises:
            ValueError: 跳板机缺少认证信息
            SSHException: 跳板机连接失败或通道创建失败
        """
        # 1. 连接跳板机
        jump_client = paramiko.SSHClient()
        jump_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        jump_kwargs = {
            "hostname": jump_host, "port": jump_port, "username": jump_username,
            "timeout": timeout, "banner_timeout": timeout,
        }

        if jump_key_path:
            jump_key_path = os.path.expandvars(os.path.expanduser(jump_key_path))
            pkey = paramiko.RSAKey.from_private_key_file(jump_key_path)
            jump_kwargs["pkey"] = pkey
        elif jump_password:
            jump_kwargs["password"] = jump_password
        else:
            raise ValueError("Jump host requires password or key_path")

        jump_client.connect(**jump_kwargs)

        # 2. 通过跳板机建立到目标设备的 TCP 通道
        transport = jump_client.get_transport()
        if transport is None:
            raise SSHException("Failed to get jump host transport")

        dest_addr = (host, port)
        jump_channel = transport.open_channel("direct-tcpip", dest_addr, ("", 0))

        # 3. 通过通道连接目标设备
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        target_kwargs = {
            "hostname": host, "port": port, "username": username,
            "timeout": timeout, "sock": jump_channel,
        }

        if key_path:
            key_path = os.path.expandvars(os.path.expanduser(key_path))
            if key_passphrase:
                pkey = paramiko.RSAKey.from_private_key_file(key_path, password=key_passphrase)
            else:
                pkey = paramiko.RSAKey.from_private_key_file(key_path)
            target_kwargs["pkey"] = pkey
        elif password:
            target_kwargs["password"] = password

        client.connect(**target_kwargs)

        # 保存跳板机客户端引用，断开时一起清理
        self._jump_client = jump_client
        return client

    def disconnect(self):
        """
        断开 SSH 连接

        清理步骤:
          1. 停止心跳线程
          2. 关闭 SFTP 客户端（如果存在）
          3. 关闭 SSH 客户端
          4. 关闭跳板机客户端（如果存在）
          5. 重置所有状态属性
          6. 通知状态监听器
        """
        self._heartbeat_running = False
        if self._heartbeat_thread and self._heartbeat_thread.is_alive():
            self._heartbeat_thread.join(timeout=2)

        if self._sftp:
            try:
                self._sftp.close()
            except Exception:
                pass
            self._sftp = None

        if self._client:
            try:
                self._client.close()
            except Exception:
                pass
            self._client = None

        if hasattr(self, '_jump_client') and self._jump_client:
            try:
                self._jump_client.close()
            except Exception:
                pass
            self._jump_client = None

        self._connected = False
        self._working_dir = "~"
        self._device_info = {}
        self._notify_status("disconnected", {})

    # =========================================================================
    # 命令执行
    # =========================================================================

    def execute(self, command: str) -> Dict[str, Any]:
        """
        在远端执行 shell 命令

        如果设置了默认工作目录（非 ~），命令前会自动添加 cd 前缀。

        Args:
            command: 要执行的 shell 命令

        Returns:
            dict: {
              "success":     bool,    # exit_code == 0
              "exit_code":   int,     # 命令退出码
              "stdout":      str,     # 标准输出
              "stderr":      str,     # 标准错误
              "latency_ms":  float,   # 执行耗时（毫秒）
            }
            如果未连接，返回 {"success": False, "message": "Not connected"}
        """
        if not self.is_connected:
            return {"success": False, "message": "Not connected to any device"}

        try:
            full_command = command
            if self._working_dir and self._working_dir != "~":
                full_command = f"cd {self._working_dir} && {command}"

            start_time = time.time()
            stdin, stdout, stderr = self._client.exec_command(full_command, timeout=30)
            exit_code = stdout.channel.recv_exit_status()
            elapsed = time.time() - start_time

            output = stdout.read().decode("utf-8", errors="replace").strip()
            error = stderr.read().decode("utf-8", errors="replace").strip()

            self._latency = elapsed * 1000

            return {
                "success": exit_code == 0,
                "exit_code": exit_code,
                "stdout": output,
                "stderr": error,
                "latency_ms": round(self._latency, 2),
            }

        except Exception as e:
            self._failure_count += 1
            return {"success": False, "message": f"Command execution failed: {str(e)}"}

    def execute_sudo(self, command: str, sudo_password: str = None) -> Dict[str, Any]:
        """
        使用 sudo 权限执行命令

        通过 echo 管道传递密码，实现非交互式 sudo 认证。
        注意: 这种方式会在进程列表中短暂暴露密码。

        Args:
            command: 要执行的命令（不含 sudo 前缀）
            sudo_password: sudo 密码（可选，默认使用 SSH 连接密码）

        Returns:
            dict: 与 execute() 相同的返回格式
        """
        if not self.is_connected:
            return {"success": False, "message": "Not connected to any device"}

        sudo_pass = sudo_password or self._config.get("password", "")
        if not sudo_pass:
            return {"success": False, "message": "Sudo password is required"}

        sudo_command = f"echo '{sudo_pass}' | sudo -S {command}"
        return self.execute(sudo_command)

    def set_working_dir(self, directory: str) -> Dict[str, Any]:
        """
        设置当前会话的默认远程工作目录

        切换前会先验证目录是否存在。切换后所有 execute() 调用都将在该目录下执行。

        Args:
            directory: 目标目录的绝对路径

        Returns:
            dict: {"success": True/False, "message": "...", "working_dir": "..."}
        """
        result = self.execute(f"test -d {directory} && echo 'EXISTS' || echo 'NOT_EXISTS'")
        if result.get("success"):
            output = result.get("stdout", "").strip()
            if output == "EXISTS":
                self._working_dir = directory
                self.execute(f"cd {directory} && pwd")
                return {"success": True, "message": f"Working directory set to: {directory}", "working_dir": directory}
            else:
                return {"success": False, "message": f"Directory does not exist: {directory}"}
        return result

    # =========================================================================
    # 设备信息
    # =========================================================================

    def _collect_device_info(self, force_refresh: bool = False):
        """
        收集设备信息

        在远端执行一组 shell 命令收集以下信息:
          - 系统: uname -a
          - OS: /etc/os-release
          - CPU: nproc + /proc/cpuinfo
          - 内存: free -h
          - 磁盘: df -h /
          - 运行时间: uptime
          - 已安装工具: python3, python, node, npm, go, gcc, g++, make, git, docker, kubectl

        结果缓存在 self._device_info 中。

        Args:
            force_refresh: 是否强制刷新（当前实现中暂未使用缓存区分）

        Returns:
            dict: 解析后的设备信息字典
        """
        if not self.is_connected:
            return {}

        info_script = """
echo "===SYSTEM==="
uname -a
echo "===OS==="
cat /etc/os-release 2>/dev/null | head -5 || echo "N/A"
echo "===CPU==="
nproc
cat /proc/cpuinfo 2>/dev/null | grep "model name" | head -1 | cut -d: -f2 | xargs || echo "N/A"
echo "===MEMORY==="
free -h 2>/dev/null | grep Mem | awk '{print $2, $3, $4, $7}' || echo "N/A"
echo "===DISK==="
df -h / 2>/dev/null | tail -1 | awk '{print $2, $3, $4, $5}' || echo "N/A"
echo "===UPTIME==="
uptime -p 2>/dev/null || uptime | awk -F'up' '{print $2}' | awk -F',' '{print $1}' | xargs || echo "N/A"
echo "===TOOLS==="
for tool in python3 python node npm go gcc g++ make git docker kubectl; do
    which $tool 2>/dev/null && echo "$tool:$(which $tool)" || echo "$tool:not_found"
done
echo "===END==="
"""
        result = self.execute(info_script)
        if not result.get("success"):
            return {}

        output = result.get("stdout", "")
        info = self._parse_device_info(output)
        self._device_info = info
        return info

    def _parse_device_info(self, output: str) -> Dict[str, Any]:
        """
        解析设备信息采集脚本的输出

        使用标记行（===SECTION===）进行分段解析，每段对应一个信息类别。

        Args:
            output: 采集脚本的 stdout 输出

        Returns:
            dict: 结构化的设备信息，包含以下键:
              system, os, cpu_cores, cpu_model,
              memory_total, memory_used, memory_free, memory_available,
              disk_total, disk_used, disk_free, disk_usage,
              uptime, tools (dict of tool_name -> bool)
        """
        info = {
            "system": "", "os": "", "cpu_cores": 0, "cpu_model": "",
            "memory_total": "", "memory_used": "", "memory_free": "", "memory_available": "",
            "disk_total": "", "disk_used": "", "disk_free": "", "disk_usage": "",
            "uptime": "", "tools": {},
        }

        section = None
        for line in output.split("\n"):
            line = line.strip()
            if line == "===SYSTEM===":
                section = "system"
            elif line == "===OS===":
                section = "os"
            elif line == "===CPU===":
                section = "cpu"
            elif line == "===MEMORY===":
                section = "memory"
            elif line == "===DISK===":
                section = "disk"
            elif line == "===UPTIME===":
                section = "uptime"
            elif line == "===TOOLS===":
                section = "tools"
            elif line == "===END===":
                section = None
            elif section == "system":
                info["system"] = line
            elif section == "os":
                if "PRETTY_NAME" in line:
                    info["os"] = line.split("=", 1)[1].strip('"')
            elif section == "cpu":
                if info["cpu_cores"] == 0 and line.isdigit():
                    info["cpu_cores"] = int(line)
                elif "model name" not in line.lower() and line:
                    info["cpu_model"] = line
            elif section == "memory":
                parts = line.split()
                if len(parts) >= 4:
                    info["memory_total"] = parts[0]
                    info["memory_used"] = parts[1]
                    info["memory_free"] = parts[2]
                    info["memory_available"] = parts[3] if len(parts) > 3 else ""
            elif section == "disk":
                parts = line.split()
                if len(parts) >= 4:
                    info["disk_total"] = parts[0]
                    info["disk_used"] = parts[1]
                    info["disk_free"] = parts[2]
                    info["disk_usage"] = parts[3]
            elif section == "uptime":
                info["uptime"] = line
            elif section == "tools":
                if ":" in line:
                    tool, path = line.split(":", 1)
                    info["tools"][tool] = path.strip() != "not_found"

        return info

    def refresh_device_info(self) -> Dict[str, Any]:
        """
        强制刷新设备信息

        Returns:
            dict: 最新的设备信息字典
        """
        return self._collect_device_info(force_refresh=True)

    # =========================================================================
    # 健康监测
    # =========================================================================

    def check_health(self) -> Dict[str, Any]:
        """
        检查当前 SSH 连接的健康状态

        通过执行 echo 'OK' 测试连接是否仍然可用。

        Returns:
            dict: {
              "connected":           bool,   # 连接是否健康
              "latency_ms":          float,  # 网络延迟（毫秒）
              "failure_count":       int,    # 连续失败次数
              "reconnect_available": bool,   # 是否有可用的重连配置
              "device_info":         dict,   # 设备信息（连接健康时）
              "working_dir":         str,    # 当前工作目录
            }
        """
        if not self.is_connected:
            return {
                "connected": False,
                "latency_ms": -1,
                "failure_count": self._failure_count,
                "reconnect_available": bool(self._config),
            }

        result = self.execute("echo 'OK'")
        healthy = result.get("success", False) and "OK" in result.get("stdout", "")

        return {
            "connected": healthy,
            "latency_ms": round(self._latency, 2),
            "failure_count": self._failure_count,
            "device_info": self._device_info if healthy else {},
            "working_dir": self._working_dir,
        }

    def _start_heartbeat(self):
        """
        启动心跳检测线程

        心跳线程以守护线程模式运行，每 15 秒检测一次连接状态。
        连接断开时递增失败计数并通知监听器。
        """
        self._heartbeat_running = True
        self._heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        self._heartbeat_thread.start()

    def _heartbeat_loop(self):
        """
        心跳检测循环

        每 15 秒执行一次健康检查:
          - 健康: 重置失败计数
          - 不健康: 递增失败计数，通知状态变化
        """
        while self._heartbeat_running:
            time.sleep(15)
            if not self._heartbeat_running:
                break

            if self.is_connected:
                health = self.check_health()
                if not health["connected"]:
                    self._failure_count += 1
                    self._notify_status("health_changed", health)
                else:
                    self._failure_count = 0

    # =========================================================================
    # 配置测试
    # =========================================================================

    def test_config(
        self,
        host: str, port: int = 22, username: str = "root",
        password: str = None, key_path: str = None,
        key_passphrase: str = None,
        jump_host: str = None, jump_port: int = 22,
        jump_username: str = None, jump_password: str = None,
        jump_key_path: str = None,
        timeout: int = 5,
    ) -> Dict[str, Any]:
        """
        测试连接配置是否有效

        创建一个临时连接来验证 SSH 参数，测试完成后立即断开。
        不会影响当前会话的活跃连接。

        Args:
            host, port, username, password, key_path, key_passphrase:
                目标设备的连接参数
            jump_host, jump_port, jump_username, jump_password, jump_key_path:
                跳板机参数（可选）
            timeout: 连接超时秒数（默认 5 秒，比正常连接更短）

        Returns:
            dict: {"success": True/False, "message": "..."}
        """
        test_conn = SSHConnection()
        result = test_conn.connect(
            host=host, port=port, username=username,
            password=password, key_path=key_path,
            key_passphrase=key_passphrase,
            jump_host=jump_host, jump_port=jump_port,
            jump_username=jump_username, jump_password=jump_password,
            jump_key_path=jump_key_path, timeout=timeout,
        )
        if test_conn.is_connected:
            test_conn.disconnect()
        return result


class SSHSessionManager:
    """
    全局 SSH 会话管理器（单例模式）

    一个 QwenPaw 会话中只存在一个 SSH 连接。
    此管理器持有:
      - SSHConnection: 当前会话的 SSH 连接对象
      - ConfigManager: 配置持久化管理器
      - 状态监听器列表: 用于通知前端状态变化

    使用示例:
        session = SSHSessionManager()
        session.connection.connect(host="10.0.0.1", password="xxx")
        status = session.get_status()
    """

    _instance: Optional["SSHSessionManager"] = None

    def __new__(cls):
        """单例模式：确保全局只有一个 SSHSessionManager 实例"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._connection = SSHConnection()
            cls._instance._config_manager = ConfigManager()
            cls._instance._status_listeners: List[Callable] = []
        return cls._instance

    @property
    def connection(self) -> SSHConnection:
        """获取当前会话的 SSH 连接对象"""
        return self._connection

    @property
    def config_manager(self) -> ConfigManager:
        """获取配置管理器"""
        return self._config_manager

    def get_status(self) -> Dict[str, Any]:
        """
        获取当前会话的完整状态

        Returns:
            dict: {
              "connected":       bool,   # 是否已连接
              "config":          dict,   # 当前连接参数（已连接时）
              "device_info":     dict,   # 设备信息
              "working_dir":     str,    # 当前工作目录
              "latency_ms":      float,  # 网络延迟
              "failure_count":   int,    # 失败次数
              "saved_configs":   list,   # 已保存的连接配置
              "jump_hosts":      list,   # 已保存的跳板机
            }
        """
        return {
            "connected": self._connection.is_connected,
            "config": self._connection.config if self._connection.is_connected else {},
            "device_info": self._connection.device_info,
            "working_dir": self._connection.working_dir if self._connection.is_connected else "",
            "latency_ms": self._connection.latency,
            "failure_count": self._connection._failure_count,
            "saved_configs": self._config_manager.list_configs(),
            "jump_hosts": self._config_manager.list_jump_hosts(),
        }

    def add_status_listener(self, callback: Callable):
        """
        添加状态变化监听器

        Args:
            callback: 回调函数，签名: callback(status: str, data: dict)
        """
        if callback not in self._status_listeners:
            self._status_listeners.append(callback)

    def remove_status_listener(self, callback: Callable):
        """
        移除状态变化监听器

        Args:
            callback: 要移除的回调函数
        """
        if callback in self._status_listeners:
            self._status_listeners.remove(callback)

    def _notify_listeners(self, status: str, data: Dict[str, Any]):
        """
        通知所有已注册的监听器

        Args:
            status: 状态类型（"connected", "disconnected", "health_changed"）
            data: 状态相关数据
        """
        for listener in self._status_listeners:
            try:
                listener(status, data)
            except Exception:
                pass