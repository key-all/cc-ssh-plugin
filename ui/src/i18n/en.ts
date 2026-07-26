// CC SSH Plugin - English language pack
import type { I18nMessages } from "./zh";

const en: I18nMessages = {
  // General
  app_name: "CC SSH",
  save: "Save",
  cancel: "Cancel",
  edit: "Edit",
  delete: "Delete",
  connect: "Connect",
  disconnect: "Disconnect",
  test: "Test",
  refresh: "Refresh",
  confirm: "Confirm",
  close: "Close",
  loading: "Loading...",
  no_data: "No data",

  // Connection status
  connected: "Connected",
  disconnected: "Disconnected",
  connecting: "Connecting...",
  reconnecting: "Reconnecting...",
  reconnecting_prompt: "Connection lost, click to reconnect",
  reconnect: "Reconnect",

  // Status bar
  status_bar_title: "SSH Status",
  latency: "Latency",
  latency_unit: "ms",
  not_connected: "Not connected to any device",
  click_to_manage: "Click to manage connections",

  // Connection manager page
  connection_manager: "Connection Manager",
  new_connection: "New Connection",
  edit_connection: "Edit Connection",
  delete_connection: "Delete Connection",
  delete_confirm: "Are you sure you want to delete this connection?",
  delete_confirm_description:
    "If currently connected, it will disconnect first before deleting.",

  // Connection form
  connection_name: "Name",
  connection_name_placeholder: "e.g. Production Server",
  host: "Host",
  host_placeholder: "e.g. 192.168.0.106",
  port: "Port",
  username: "Username",
  password: "Password",
  password_placeholder: "Enter password",
  password_set: "Set",
  key_path: "SSH Key Path",
  key_path_placeholder: "e.g. C:\\Users\\me\\.ssh\\id_rsa",
  key_passphrase: "Key Passphrase",
  key_passphrase_set: "Set",
  working_dir: "Default Working Directory",
  working_dir_placeholder: "e.g. /workspace/app",
  working_dir_empty: "No working directory set",
  test_connection: "Test Connection",
  test_success: "Connection test successful",
  test_failed: "Connection test failed",

  // Jump host
  jump_host: "Jump Host",
  new_jump_host: "New Jump Host",
  edit_jump_host: "Edit Jump Host",
  delete_jump_host: "Delete Jump Host",
  jump_host_select: "Select Jump Host (optional)",
  jump_host_none: "Direct (no jump host)",
  jump_host_name: "Jump Host Name",
  jump_host_name_placeholder: "e.g. Bastion",
  jump_host_placeholder: "Jump Host Address",

  // Device info
  device_info: "Device Info",
  system: "System",
  architecture: "Architecture",
  cpu: "CPU",
  memory: "Memory",
  disk: "Disk",
  uptime: "Uptime",
  tools: "Installed Tools",
  refresh_device_info: "Refresh Device Info",

  // Health status
  health_status: "Health Status",
  healthy: "Healthy",
  unhealthy: "Unhealthy",
  failure_count: "Failure Count",

  // Operation tips
  connect_success: "Connected successfully",
  connect_failed: "Connection failed",
  disconnect_success: "Disconnected",
  save_success: "Saved successfully",
  save_failed: "Save failed",
  delete_success: "Deleted successfully",
  command_executed: "Command executed",
  working_dir_updated: "Working directory updated",

  // Switch
  switch_on: "ON",
  switch_off: "OFF",
};

export default en;