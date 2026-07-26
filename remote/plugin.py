# =============================================================================
# CC SSH Plugin - Main Entry Point (plugin.py)
# =============================================================================
# QwenPaw 2.x 插件后端入口模块
# 此模块是 QwenPaw 框架与 CC SSH 插件之间的桥梁，负责：
#   1. 接收并路由前端 UI 发送的命令（on_command）
#   2. 接收并处理用户在聊天中输入的 /CC 指令（on_message）
#   3. 为前端提供初始数据（get_frontend_data）
#
# 支持的前端命令:
#   connect, disconnect        - SSH 连接管理
#   execute, sudo, cd          - 远程命令执行
#   status, health, device_info - 状态查询
#   test_connection            - 连接配置测试
#   save/delete/get/list_connections     - 连接配置 CRUD
#   save/delete/list_jump_hosts          - 跳板机配置 CRUD
#   update_working_dir         - 更新工作目录
# =============================================================================

import json
from typing import Dict, Any, Optional

from .ssh_manager import SSHSessionManager
from .command_handler import CommandHandler


class CCSSHPlugin:
    """
    CC SSH 插件主类

    QwenPaw 框架通过 plugin 实例与此插件交互。
    框架会在以下时机调用对应方法:
      - on_message(message, context): 用户在聊天输入框中发送 /CC 命令时
      - on_command(command, args): 前端 UI 组件需要后端数据时
      - get_frontend_data(): 前端页面首次加载时获取初始数据
    """

    def __init__(self):
        """初始化插件：创建会话管理器和命令处理器"""
        self._session = SSHSessionManager()
        self._command_handler = CommandHandler()

    # =========================================================================
    # QwenPaw 框架接口
    # =========================================================================

    def on_message(self, message: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        处理来自 QwenPaw 聊天消息（框架回调）

        当用户在聊天输入框中输入以 /CC 开头的消息时，QwenPaw 框架
        自动将消息路由到此方法。

        Args:
            message: 用户输入的完整消息文本 (如 "/CC connect root@192.168.0.106 password=xxx")
            context: 消息上下文（可选），包含会话信息等

        Returns:
            dict: 包含 success 状态和相应数据的字典
        """
        return self._command_handler.handle_message(message)

    def on_command(self, command: str, args: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        处理前端 UI 发送的命令（框架回调）

        前端 React 组件通过此接口与后端交互，所有操作以命令名+参数的形式传递。

        Args:
            command: 命令名称，如 "connect", "status", "save_connection" 等
            args: 命令参数，根据命令不同而不同

        Returns:
            dict: 包含 success 状态和相应数据的字典

        支持的命令列表:
            SSH 连接管理:
              connect       - 建立 SSH 连接（需要 host, username, password/key_path 等参数）
              disconnect    - 断开当前 SSH 连接（无参数）
              test_connection - 测试连接配置（不保存，需提供所有连接参数）

            远程命令执行:
              execute       - 在远端执行命令（需要 command 参数）
              sudo          - 以 sudo 权限执行命令（需要 command, 可选 sudo_password）
              cd            - 切换默认工作目录（需要 directory 参数）

            状态查询:
              status        - 获取当前会话完整状态
              health        - 检查 SSH 连接健康状态
              device_info   - 强制刷新设备信息

            连接配置管理:
              save_connection   - 保存连接配置（加密存储密码）
              delete_connection - 删除连接配置（需要 id）
              get_connection    - 获取单个配置详情（需要 id，含解密密码）
              list_connections  - 列出所有连接配置（不含密码）

            跳板机管理:
              save_jump_host    - 保存跳板机配置
              delete_jump_host  - 删除跳板机配置（需要 id）
              list_jump_hosts   - 列出所有跳板机配置

            工作目录:
              update_working_dir - 更新连接配置的默认工作目录（需要 id, working_dir）
        """
        args = args or {}

        if command == "connect":
            return self._session.connection.connect(**args)

        elif command == "disconnect":
            self._session.connection.disconnect()
            return {"success": True, "message": "Disconnected"}

        elif command == "execute":
            return self._session.connection.execute(args.get("command", ""))

        elif command == "sudo":
            return self._session.connection.execute_sudo(
                args.get("command", ""),
                args.get("sudo_password")
            )

        elif command == "cd":
            return self._session.connection.set_working_dir(args.get("directory", "~"))

        elif command == "status":
            return self._session.get_status()

        elif command == "health":
            return self._session.connection.check_health()

        elif command == "device_info":
            return self._session.connection.refresh_device_info()

        elif command == "test_connection":
            return self._session.connection.test_config(**args)

        elif command == "save_connection":
            return self._session.config_manager.save_connection(args)

        elif command == "delete_connection":
            return self._session.config_manager.delete_connection(args.get("id", ""))

        elif command == "get_connection":
            return self._session.config_manager.get_connection(args.get("id", ""))

        elif command == "list_connections":
            return {"connections": self._session.config_manager.list_configs()}

        elif command == "save_jump_host":
            return self._session.config_manager.save_jump_host(args)

        elif command == "delete_jump_host":
            return self._session.config_manager.delete_jump_host(args.get("id", ""))

        elif command == "list_jump_hosts":
            return {"jump_hosts": self._session.config_manager.list_jump_hosts()}

        elif command == "update_working_dir":
            config_id = args.get("id")
            working_dir = args.get("working_dir", "~")
            config = self._session.config_manager.get_connection(config_id)
            if config:
                config["working_dir"] = working_dir
                self._session.config_manager.save_connection(config)
                return {"success": True, "message": "Working directory updated"}
            return {"success": False, "message": "Configuration not found"}

        else:
            return {"success": False, "message": f"Unknown command: {command}"}

    def get_frontend_data(self) -> Dict[str, Any]:
        """
        返回前端初始化所需的数据（框架回调）

        前端页面首次加载时，QwenPaw 框架调用此方法获取初始数据。

        Returns:
            dict: 包含以下键:
              - status:      当前会话状态（连接状态、设备信息、延迟等）
              - connections: 所有已保存的连接配置列表
              - jump_hosts:  所有已保存的跳板机配置列表
        """
        return {
            "status": self._session.get_status(),
            "connections": self._session.config_manager.list_configs(),
            "jump_hosts": self._session.config_manager.list_jump_hosts(),
        }


# =============================================================================
# 插件实例
# QwenPaw 框架通过此变量加载插件，变量名必须为 'plugin'
# =============================================================================
plugin = CCSSHPlugin()