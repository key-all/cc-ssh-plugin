# =============================================================================
# CC SSH Plugin - Remote Package
# =============================================================================
# QwenPaw 2.x SSH 远程管理插件后端
#
# 架构概览:
#   plugin.py          - 插件主入口，QwenPaw 框架通过此模块加载插件
#   ssh_manager.py     - SSH 连接管理：连接/断开/命令执行/跳板机/健康监测
#   config.py           - 配置持久化：加密存储连接配置和跳板机配置
#   command_handler.py  - /CC 命令解析：将用户输入映射到具体操作
#
# 数据流:
#   用户输入 /CC 命令
#     -> QwenPaw 框架路由到 plugin.on_message()
#     -> CommandHandler.handle_message() 解析命令
#     -> SSHConnection.execute() 在远端执行
#     -> 结果返回给用户
#
# 前端交互:
#   前端 UI 组件
#     -> 通过 plugin.on_command() 调用后端方法
#     -> 返回 JSON 数据供前端渲染
# =============================================================================

from .plugin import plugin, CCSSHPlugin
from .ssh_manager import SSHSessionManager, SSHConnection
from .config import ConfigManager
from .command_handler import CommandHandler

__version__ = "0.1.0"
__all__ = [
    "plugin",           # QwenPaw 加载的插件实例
    "CCSSHPlugin",      # 插件主类
    "SSHSessionManager", # 全局会话管理器（单例）
    "SSHConnection",    # 单个 SSH 连接管理
    "ConfigManager",    # 配置持久化管理
    "CommandHandler",   # /CC 命令处理器
]