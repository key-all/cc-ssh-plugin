# CC SSH

<div align="center">

**QwenPaw 远程 SSH 执行插件 · 在聊天中管理你的服务器**

[![Version](https://img.shields.io/badge/version-0.1.0-blue)](plugin.json)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-QwenPaw%202.x-orange)](https://platform.agentscope.io)

</div>

---

## 简介

**CC SSH** 是一个 QwenPaw 平台插件，让你在聊天会话中直接管理远程 SSH 服务器。只需输入 `/CC` 命令，即可建立连接、执行命令、查看设备信息——无需离开聊天窗口。

支持**跳板机（Bastion/Jump Host）**透传，安全访问内网设备；支持**密码认证**和**私钥认证**两种方式；配置信息通过 AES 加密持久化存储。

---

## 目录

- [功能特性](#功能特性)
- [项目结构](#项目结构)
- [架构设计](#架构设计)
- [快速开始](#快速开始)
  - [环境要求](#环境要求)
  - [构建打包](#构建打包)
  - [平台安装](#平台安装)
- [使用指南](#使用指南)
  - [聊天命令 (/CC)](#聊天命令-cc)
  - [前端管理面板](#前端管理面板)
- [API 参考](#api-参考)
- [安全机制](#安全机制)
- [技术栈](#技术栈)
- [许可证](#许可证)

---

## 功能特性

| 模块 | 功能 |
|------|------|
| **SSH 连接** | 密码认证、RSA/Ed25519 私钥认证、跳板机透传 |
| **远程执行** | 透明 Shell 转发、sudo 提权执行、工作目录自动切换 |
| **设备采集** | 系统信息、CPU 型号/核数、内存/磁盘用量、已安装工具链（Python/Node/Go/Docker 等） |
| **健康监测** | 15 秒心跳检测、连接失败计数、自动重连提示 |
| **配置管理** | 连接配置 CRUD、跳板机配置 CRUD、AES 加密存储 |
| **国际化** | 中文 / English 双语界面 |

---

## 项目结构

```
CC SSH/
├── plugin.json                    # 插件元数据（id、版本、入口、权限）
├── requirements.txt               # Python 依赖
├── README.md                      # 项目文档
├── .gitignore
│
├── remote/                        # 后端（Python）
│   ├── __init__.py
│   ├── plugin.py                  # 插件入口 · QwenPaw 框架桥接
│   ├── command_handler.py         # /CC 命令解析与路由
│   ├── ssh_manager.py             # SSH 连接生命周期管理
│   └── config.py                  # 配置持久化（AES 加密存储）
│
├── ui/                            # 前端（React + TypeScript）
│   ├── package.json               # Node 依赖与构建脚本
│   ├── tsconfig.json              # TypeScript 配置
│   ├── webpack.config.js          # Webpack 打包配置
│   ├── src/
│   │   ├── index.ts               # 前端入口 · 平台接口
│   │   ├── App.tsx                # 管理面板主组件
│   │   ├── components/
│   │   │   ├── ConnectionForm.tsx  # 连接表单
│   │   │   ├── ConnectionManager.tsx # 连接配置管理
│   │   │   ├── DeviceInfo.tsx     # 设备信息展示
│   │   │   └── StatusBar.tsx      # 状态栏
│   │   └── i18n/
│   │       ├── index.ts           # 国际化入口
│   │       ├── zh.ts              # 中文翻译
│   │       └── en.ts              # 英文翻译
│   └── dist/                      # 构建产物
│       └── index.js               # Webpack 打包的单文件输出
│
├── scripts/                       # 构建脚本
│   ├── package.ps1                # Windows 打包脚本
│   └── package.sh                 # Linux/macOS 打包脚本
│
└── dist/                          # 发布目录
    └── qwenpaw-remote-plugin-0.1.0.zip  # 最终插件包
```

---

## 架构设计

```
┌──────────────────────────────────────────────────┐
│                  QwenPaw 平台                      │
│                                                    │
│  ┌─────────────┐        ┌──────────────────────┐  │
│  │  聊天输入框   │───────▶│  CCSSHPlugin         │  │
│  │  /CC 命令    │        │  on_message()        │  │
│  └─────────────┘        └──────────┬───────────┘  │
│                                    │               │
│  ┌─────────────┐        ┌──────────▼───────────┐  │
│  │  管理面板     │◀──────▶│  CommandHandler      │  │
│  │  (React UI)  │        │  parse_cc_command()  │  │
│  └─────────────┘        └──────────┬───────────┘  │
│                                    │               │
│  ┌─────────────┐        ┌──────────▼───────────┐  │
│  │  状态栏      │◀──────▶│  SSHSessionManager    │  │
│  │  (StatusBar) │        │  ┌─────────────────┐ │  │
│  └─────────────┘        │  │ SSHConnection    │ │  │
│                         │  │ · connect()      │ │  │
│                         │  │ · execute()      │ │  │
│                         │  │ · heartbeat()    │ │  │
│                         │  └─────────────────┘ │  │
│                         │  ┌─────────────────┐ │  │
│                         │  │ ConfigManager   │ │  │
│                         │  │ · AES encrypt    │ │  │
│                         │  │ · JSON persist   │ │  │
│                         │  └─────────────────┘ │  │
│                         └──────────────────────┘  │
└──────────────────────────────────────────────────┘
```

**数据流：**

1. **聊天输入** → `on_message()` → `CommandHandler` 解析 `/CC` 命令 → `SSHConnection` 执行
2. **管理面板** → `on_command()` → 直接路由到 `SSHConnection` 或 `ConfigManager`
3. **状态栏** → 通过 `get_frontend_data()` 获取连接状态和设备信息

---

## 快速开始

### 环境要求

| 环境 | 版本要求 |
|------|----------|
| QwenPaw 平台 | >= 2.0.0 |
| Python | >= 3.8 |
| Node.js | >= 16 |
| npm | >= 8 |

### 构建打包

**Windows（PowerShell）：**

```powershell
.\scripts\package.ps1
```

**Linux / macOS：**

```bash
chmod +x scripts/package.sh
./scripts/package.sh
```

脚本会自动：
1. 读取 `plugin.json` 版本号
2. 安装 npm 依赖并构建前端
3. 验证构建产物
4. 打包为 `dist/qwenpaw-remote-plugin-0.1.0.zip`

### 平台安装

在 [QwenPaw 插件发布平台](https://platform.agentscope.io/plugins/publish) 上传 `dist/qwenpaw-remote-plugin-0.1.0.zip`，平台会自动安装并激活插件。

---

## 使用指南

### 聊天命令 (/CC)

在聊天输入框中以 `/CC` 开头输入命令：

#### 建立连接

```bash
# 密码认证
/CC connect root@192.168.0.106 password=your_password

# 私钥认证
/CC connect root@192.168.0.106 key_path=~/.ssh/id_rsa

# 指定端口
/CC connect root@192.168.0.106 password=xxx port=2222

# 通过跳板机连接（使用已保存的跳板机）
/CC connect root@10.0.0.12 jump_name=my-bastion

# 通过跳板机连接（临时指定参数）
/CC connect root@10.0.0.12 jump_host=gw.example.com jump_username=root jump_password=xxx
```

#### 执行命令

```bash
# 透明转发：在远端直接执行 shell 命令
/CC ls -la /var/log
/CC docker ps
/CC systemctl status nginx
/CC df -h

# 中文语法
/CC 执行 top -n 1

# sudo 提权
/CC sudo systemctl restart nginx
/CC sudo apt update

# 切换工作目录
/CC cd /var/www
/CC cd /home/deploy
```

#### 查看状态

```bash
# 查看当前会话完整状态
/CC

# 断开连接
/CC disconnect
```

#### connect 命令完整参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `password` | SSH 密码 | `password=mypass` |
| `key_path` | 私钥文件路径 | `key_path=~/.ssh/id_rsa` |
| `key_passphrase` | 私钥口令 | `key_passphrase=xxx` |
| `port` | SSH 端口（默认 22） | `port=2222` |
| `timeout` | 连接超时秒数（默认 10） | `timeout=5` |
| `jump_name` | 已保存的跳板机名称 | `jump_name=bastion` |
| `jump_host` | 临时跳板机地址 | `jump_host=gw.example.com` |
| `jump_port` | 跳板机端口（默认 22） | `jump_port=22` |
| `jump_username` | 跳板机用户名 | `jump_username=root` |
| `jump_password` | 跳板机密码 | `jump_password=xxx` |
| `jump_key_path` | 跳板机私钥路径 | `jump_key_path=~/.ssh/id_rsa` |

### 前端管理面板

插件提供两个前端组件：

**管理面板（Manager）：**

- 可视化连接表单，支持密码、私钥、跳板机配置
- 连接配置管理：保存、编辑、删除连接和跳板机配置
- 设备信息面板：实时展示系统、CPU、内存、磁盘、已安装工具
- 一键连接已保存的配置

**状态栏（StatusBar）：**

- 实时显示当前连接状态（在线/离线）
- 显示目标主机地址和端口
- 显示网络延迟（毫秒）

---

## API 参考

### 后端命令接口

前端通过 `on_command(command, args)` 调用后端，支持以下命令：

| 命令 | 参数 | 说明 |
|------|------|------|
| `connect` | `host`, `username`, `password/key_path`, ... | 建立 SSH 连接 |
| `disconnect` | — | 断开当前连接 |
| `execute` | `command` | 执行远程命令 |
| `sudo` | `command`, `sudo_password` | sudo 提权执行 |
| `cd` | `directory` | 切换工作目录 |
| `status` | — | 获取完整状态 |
| `health` | — | 检查连接健康 |
| `device_info` | — | 刷新设备信息 |
| `test_connection` | 连接参数 | 测试连接配置 |
| `save_connection` | 配置对象 | 保存连接配置 |
| `delete_connection` | `id` | 删除连接配置 |
| `get_connection` | `id` | 获取配置详情（含解密密码） |
| `list_connections` | — | 列出所有连接配置 |
| `save_jump_host` | 配置对象 | 保存跳板机配置 |
| `delete_jump_host` | `id` | 删除跳板机配置 |
| `list_jump_hosts` | — | 列出所有跳板机配置 |
| `update_working_dir` | `id`, `working_dir` | 更新工作目录 |

### 返回格式

所有后端接口统一返回：

```json
{
  "success": true,
  "message": "操作结果描述",
  // ... 其他字段
}
```

命令执行时额外返回：

```json
{
  "success": true,
  "exit_code": 0,
  "stdout": "命令输出",
  "stderr": "错误输出",
  "latency_ms": 12.5
}
```

---

## 安全机制

### 配置加密存储

配置存储在 `<工作目录>/.qwenpaw/cc_ssh/` 下：

| 文件 | 内容 |
|------|------|
| `connections.json` | 连接配置（密码/口令已加密） |
| `jump_hosts.json` | 跳板机配置（密码/口令已加密） |

加密方案：
- **PBKDF2-SHA256** 派生 256 位 AES 密钥（10 万次迭代）
- **Fernet**（AES-128-CBC + HMAC）加密敏感字段
- 列出配置时仅返回 `has_password` / `has_key` 布尔标记
- 仅在获取单个配置详情时解密返回明文

### 安全注意事项

- 密码通过 `echo` 管道传递给 `sudo -S`，在进程列表中短暂可见
- 当前使用固定盐值派生密钥，生产环境建议使用 OS 密钥链或 HSM
- 私钥文件路径支持 `~` 和环境变量展开

---

## 技术栈

### 后端

| 技术 | 用途 |
|------|------|
| [Python 3.8+](https://www.python.org/) | 后端语言 |
| [Paramiko](https://www.paramiko.org/) | SSHv2 协议实现，连接、执行、跳板机隧道 |
| [Cryptography](https://cryptography.io/) | AES 加密（Fernet），PBKDF2 密钥派生 |

### 前端

| 技术 | 用途 |
|------|------|
| [React 18](https://react.dev/) | UI 框架 |
| [TypeScript](https://www.typescriptlang.org/) | 类型安全 |
| [Webpack 5](https://webpack.js.org/) | 模块打包（UMD 输出） |
| [CSS Modules](https://github.com/css-modules/css-modules) | 样式隔离 |

### 构建与部署

| 工具 | 用途 |
|------|------|
| PowerShell / Bash | 跨平台打包脚本 |
| Git | 版本管理 |
| GitHub | 代码托管与发布 |

---

## 许可证

本项目基于 [MIT License](LICENSE) 开源。

---

<div align="center">

**CC SSH** — 让远程管理像聊天一样简单

</div>