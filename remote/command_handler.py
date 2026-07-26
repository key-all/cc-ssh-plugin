# =============================================================================
# CC SSH Plugin - Command Handler (command_handler.py)
# =============================================================================
# /CC 命令解析与路由模块
#
# 负责将用户在聊天中输入的 /CC 命令解析为具体操作并执行。
#
# 支持的命令格式:
#   /CC                                 查看当前会话状态
#   /CC connect user@host [options]     建立 SSH 连接
#   /CC disconnect                      断开 SSH 连接
#   /CC <shell_command>                 在远端执行任意 shell 命令
#   /CC 执行 <shell_command>            在远端执行命令（中文语法）
#   /CC cd <directory>                  切换默认远程工作目录
#   /CC sudo <command>                  以 sudo 权限执行命令
#
# connect 命令支持的选项:
#   password=xxx         密码认证
#   key_path=xxx         SSH 私钥路径
#   key_passphrase=xxx   私钥口令
#   port=22              SSH 端口
#   timeout=10           连接超时（秒）
#   jump_name=xxx        使用已保存的跳板机（按名称）
#   jump_host=xxx        临时指定跳板机地址
#   jump_port=22         跳板机端口
#   jump_username=xxx    跳板机用户名
#   jump_password=xxx    跳板机密码
#   jump_key_path=xxx    跳板机私钥路径
# =============================================================================

import re
import shlex
from typing import Dict, Any, Optional

from .ssh_manager import SSHSessionManager


class CommandHandler:
    """
    /CC 命令处理器

    解析用户输入的 /CC 命令并路由到相应的操作。
    命令解析流程:
      1. 去除 /CC 前缀
      2. 使用 shlex 分词（支持引号参数）
      3. 根据第一个词判断命令类型
      4. 调用对应的处理方法
    """

    def __init__(self):
        """初始化命令处理器，获取全局会话管理器"""
        self._session = SSHSessionManager()

    # =========================================================================
    # 公共接口
    # =========================================================================

    def parse_cc_command(self, command_text: str) -> Dict[str, Any]:
        """
        解析 /CC 命令文本并执行

        这是命令处理的核心入口。根据命令的第一个词判断意图:
          - 空:      查看状态
          - connect: 建立连接
          - disconnect: 断开连接
          - cd:      切换工作目录
          - sudo:    特权执行
          - 执行:    中文命令执行
          - 其他:    作为 shell 命令在远端执行

        Args:
            command_text: /CC 之后的命令文本（不含 /CC 前缀）

        Returns:
            dict: 命令执行结果，包含 success 状态和相应数据
        """
        text = command_text.strip()

        # 空命令 → 查看当前会话状态
        if not text:
            return self._handle_status()

        # 使用 shlex 分词（支持 "带空格的参数" 和 '单引号参数'）
        parts = shlex.split(text)

        if len(parts) == 0:
            return self._handle_status()

        first = parts[0].lower()

        if first == "disconnect":
            return self._handle_disconnect()

        if first == "connect":
            return self._handle_connect(parts[1:])

        if first == "cd":
            if len(parts) > 1:
                return self._handle_cd(" ".join(parts[1:]))
            return {"success": False, "message": "Usage: /CC cd <directory>"}

        if first == "sudo":
            cmd = " ".join(parts[1:])
            return self._handle_sudo(cmd)

        # 中文 "执行" 前缀 → 透明转发命令
        if first == "执行":
            cmd = " ".join(parts[1:])
            return self._handle_execute(cmd)

        # 默认：将整个文本作为 shell 命令在远端执行（透明转发）
        return self._handle_execute(" ".join(parts))

    def handle_message(self, message: str) -> Dict[str, Any]:
        """
        QwenPaw 消息处理入口

        自动检测消息是否以 /CC 开头，是则解析命令，否则返回 not_cc_command。

        Args:
            message: 用户输入的完整消息

        Returns:
            dict: 命令执行结果；非 /CC 消息返回 {"type": "not_cc_command"}
        """
        if message.startswith("/CC"):
            command_text = message[3:].strip()
            return self.parse_cc_command(command_text)

        return {"success": False, "message": "Not a /CC command", "type": "not_cc_command"}

    # =========================================================================
    # 内部命令处理方法
    # =========================================================================

    def _handle_status(self) -> Dict[str, Any]:
        """
        处理 /CC 状态查询

        Returns:
            dict: 包含以下字段的完整状态信息:
              - connected:      是否已连接
              - config:         当前连接配置
              - device_info:    设备信息（系统/CPU/内存/磁盘等）
              - working_dir:    当前默认工作目录
              - latency_ms:     网络延迟（毫秒）
              - failure_count:  连接失败次数
              - saved_configs:  已保存的连接配置列表
              - jump_hosts:     已保存的跳板机列表
        """
        return self._session.get_status()

    def _handle_disconnect(self) -> Dict[str, Any]:
        """
        处理 /CC disconnect 命令

        断开当前 SSH 连接，清理所有相关资源（客户端、SFTP、跳板机、心跳线程）。

        Returns:
            dict: {"success": True, "message": "...", "connected": False}
        """
        self._session.connection.disconnect()
        return {"success": True, "message": "SSH connection disconnected", "connected": False}

    def _handle_connect(self, args: list) -> Dict[str, Any]:
        """
        处理 /CC connect 命令

        支持多种连接方式:
          - 密码认证:   /CC connect root@192.168.0.106 password=xxx
          - 私钥认证:   /CC connect root@192.168.0.106 key_path=/path/to/key
          - 跳板机(名称): /CC connect root@10.0.0.12 jump_name=bastion
          - 跳板机(参数): /CC connect root@10.0.0.12 jump_host=b.example.com jump_username=root

        Args:
            args: 命令参数列表，第一个元素为 user@host 格式的目标地址

        Returns:
            dict: {"success": True/False, "message": "...", "device_info": {...}}
        """
        if not args:
            return {"success": False, "message": "Usage: /CC connect <user@host> [options]"}

        # 解析 user@host 格式
        target = args[0]
        username = "root"
        host = target

        if "@" in target:
            username, host = target.split("@", 1)

        # 解析 key=value 格式的选项参数
        params = self._parse_kv_args(args[1:])
        port = int(params.get("port", 22))
        password = params.get("password")
        key_path = params.get("key_path")
        key_passphrase = params.get("key_passphrase")
        timeout = int(params.get("timeout", 10))

        # 跳板机参数解析
        # 优先使用 jump_name（从已保存配置中查找），否则使用临时参数
        jump_host = None
        jump_port = 22
        jump_username = None
        jump_password = None
        jump_key_path = None

        jump_name = params.get("jump_name")
        if jump_name:
            # 按名称查找已保存的跳板机配置
            jump_config = self._session.config_manager.get_connection_by_name(jump_name)
            if not jump_config:
                for jh in self._session.config_manager.list_jump_hosts():
                    if jh.get("name") == jump_name:
                        full_jh = self._session.config_manager.get_jump_host(jh["id"])
                        jump_host = full_jh.get("host")
                        jump_port = full_jh.get("port", 22)
                        jump_username = full_jh.get("username")
                        jump_password = full_jh.get("password")
                        jump_key_path = full_jh.get("key_path")
                        break
                else:
                    return {"success": False, "message": f"Jump host '{jump_name}' not found"}
            else:
                jump_host = jump_config.get("host")
                jump_port = jump_config.get("port", 22)
                jump_username = jump_config.get("username")
                jump_password = jump_config.get("password")
                jump_key_path = jump_config.get("key_path")
        else:
            # 使用临时指定的跳板机参数
            jump_host = params.get("jump_host")
            jump_port = int(params.get("jump_port", 22))
            jump_username = params.get("jump_username")
            jump_password = params.get("jump_password")
            jump_key_path = params.get("jump_key_path")

        return self._session.connection.connect(
            host=host, port=port, username=username,
            password=password, key_path=key_path,
            key_passphrase=key_passphrase,
            jump_host=jump_host, jump_port=jump_port,
            jump_username=jump_username, jump_password=jump_password,
            jump_key_path=jump_key_path, timeout=timeout,
        )

    def _handle_cd(self, directory: str) -> Dict[str, Any]:
        """
        处理 /CC cd 命令

        切换当前会话的默认远程工作目录。后续所有命令将在该目录下执行。
        切换前会验证目录是否存在。

        Args:
            directory: 目标目录的绝对路径

        Returns:
            dict: {"success": True/False, "message": "...", "working_dir": "..."}
        """
        return self._session.connection.set_working_dir(directory)

    def _handle_sudo(self, command: str, sudo_password: str = None) -> Dict[str, Any]:
        """
        处理 /CC sudo 命令

        使用 sudo 权限在远端执行命令，通过管道传递密码实现非交互式认证。

        Args:
            command: 要执行的命令（不含 sudo 前缀）
            sudo_password: sudo 密码（可选，默认使用连接密码）

        Returns:
            dict: 命令执行结果，包含 stdout/stderr/exit_code/latency_ms
        """
        return self._session.connection.execute_sudo(command, sudo_password)

    def _handle_execute(self, command: str) -> Dict[str, Any]:
        """
        处理 /CC 透明 shell 转发

        将命令原样在远端执行，如果设置了工作目录会自动添加 cd 前缀。

        Args:
            command: 要在远端执行的 shell 命令

        Returns:
            dict: 命令执行结果，包含 stdout/stderr/exit_code/latency_ms
        """
        return self._session.connection.execute(command)

    def _parse_kv_args(self, args: list) -> Dict[str, str]:
        """
        解析 key=value 格式的参数列表

        Args:
            args: 参数字符串列表，如 ["password=123", "port=2222", "flag"]

        Returns:
            dict: 解析后的键值对。无值的参数值为 True
        """
        params = {}
        for arg in args:
            if "=" in arg:
                key, value = arg.split("=", 1)
                # 去除引号
                params[key.strip()] = value.strip().strip('"').strip("'")
            else:
                params[arg] = True
        return params