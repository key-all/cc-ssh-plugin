// CC SSH Plugin - 中文语言包
const zh = {
  // 通用
  app_name: "CC SSH",
  save: "保存",
  cancel: "取消",
  edit: "编辑",
  delete: "删除",
  connect: "连接",
  disconnect: "断开",
  test: "测试",
  refresh: "刷新",
  confirm: "确认",
  close: "关闭",
  loading: "加载中...",
  no_data: "暂无数据",

  // 连接状态
  connected: "已连接",
  disconnected: "未连接",
  connecting: "连接中...",
  reconnecting: "重连中...",
  reconnecting_prompt: "连接已断开，点击重连",
  reconnect: "重连",

  // 状态栏
  status_bar_title: "SSH 状态",
  latency: "延迟",
  latency_unit: "ms",
  not_connected: "未连接任何设备",
  click_to_manage: "点击管理连接",

  // 连接管理页面
  connection_manager: "连接管理",
  new_connection: "新建连接",
  edit_connection: "编辑连接",
  delete_connection: "删除连接",
  delete_confirm: "确定要删除此连接配置吗？",
  delete_confirm_description: "如果当前正在连接，会先断开再删除。",

  // 连接配置表单
  connection_name: "配置名称",
  connection_name_placeholder: "例如：生产服务器",
  host: "主机地址",
  host_placeholder: "例如：192.168.0.106",
  port: "端口",
  username: "用户名",
  password: "密码",
  password_placeholder: "输入密码",
  password_set: "已设置",
  key_path: "SSH 私钥路径",
  key_path_placeholder: "例如：C:\\Users\\me\\.ssh\\id_rsa",
  key_passphrase: "私钥口令",
  key_passphrase_set: "已设置",
  working_dir: "默认工作目录",
  working_dir_placeholder: "例如：/workspace/app",
  working_dir_empty: "未设置工作目录",
  test_connection: "测试连接",
  test_success: "连接测试成功",
  test_failed: "连接测试失败",

  // 跳板机
  jump_host: "跳板机",
  new_jump_host: "新建跳板机",
  edit_jump_host: "编辑跳板机",
  delete_jump_host: "删除跳板机",
  jump_host_select: "选择跳板机（可选）",
  jump_host_none: "直连（不使用跳板机）",
  jump_host_name: "跳板机名称",
  jump_host_name_placeholder: "例如：堡垒机",
  jump_host_placeholder: "跳板机地址",

  // 设备信息
  device_info: "设备信息",
  system: "系统",
  architecture: "架构",
  cpu: "CPU",
  memory: "内存",
  disk: "磁盘",
  uptime: "运行时间",
  tools: "已安装工具",
  refresh_device_info: "刷新设备信息",

  // 健康状态
  health_status: "健康状态",
  healthy: "正常",
  unhealthy: "异常",
  failure_count: "失败次数",

  // 操作提示
  connect_success: "连接成功",
  connect_failed: "连接失败",
  disconnect_success: "已断开连接",
  save_success: "保存成功",
  save_failed: "保存失败",
  delete_success: "删除成功",
  command_executed: "命令已执行",
  working_dir_updated: "工作目录已更新",

  // 开关
  switch_on: "开启",
  switch_off: "关闭",
};

export default zh;
export type I18nMessages = typeof zh;