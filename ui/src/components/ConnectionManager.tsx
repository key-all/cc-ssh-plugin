// =============================================================================
// CC SSH Plugin - ConnectionManager Component (ConnectionManager.tsx)
// =============================================================================
// 连接配置管理主页面
// 插件的主要 UI 界面，管理所有 SSH 连接配置的 CRUD 操作。
//
// 功能:
//   - 连接列表展示: 显示所有已保存的 SSH 连接配置卡片
//   - 连接/断开: 点击连接按钮建立 SSH 连接，再次点击断开
//   - 新建/编辑: 打开 ConnectionForm 表单进行配置录入
//   - 删除配置: 确认后删除连接配置（自动断开当前连接）
//   - 工作目录管理: 在线编辑当前连接的工作目录
//   - 设备信息: 连接成功后显示 DeviceInfo 面板
//   - 状态消息: 成功/失败操作时显示临时提示
//   - 跳板机标识: 显示关联的跳板机名称
// =============================================================================

import React, { useState, useEffect } from "react";
import { t } from "../i18n";
import ConnectionForm from "./ConnectionForm";
import DeviceInfo from "./DeviceInfo";

interface ConnectionManagerProps {
  /** QwenPaw 框架注入的插件 API 对象 */
  plugin: any;
}

interface ConnectionItem {
  id: string;
  name: string;
  host: string;
  port: number;
  username: string;
  has_password: boolean;
  has_key: boolean;
  jump_host_id: string | null;
  working_dir: string;
  created_at: string;
  updated_at?: string;
}

const ConnectionManager: React.FC<ConnectionManagerProps> = ({ plugin }) => {
  const [connections, setConnections] = useState<ConnectionItem[]>([]);
  const [jumpHosts, setJumpHosts] = useState<Array<Record<string, any>>>([]);
  const [activeConnectionId, setActiveConnectionId] = useState<string | null>(null);
  const [connected, setConnected] = useState(false);
  const [deviceInfo, setDeviceInfo] = useState<Record<string, any>>({});
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingWorkingDir, setEditingWorkingDir] = useState<string | null>(null);
  const [newWorkingDir, setNewWorkingDir] = useState("");
  const [loading, setLoading] = useState(false);
  const [testing, setTesting] = useState(false);
  const [refreshingDevice, setRefreshingDevice] = useState(false);
  const [message, setMessage] = useState<{ type: string; text: string } | null>(null);

  const fetchData = async () => {
    try {
      const [connResult, jumpResult, statusResult] = await Promise.all([
        plugin.onCommand("list_connections", {}),
        plugin.onCommand("list_jump_hosts", {}),
        plugin.onCommand("status", {}),
      ]);
      setConnections(connResult?.connections || []);
      setJumpHosts(jumpResult?.jump_hosts || []);
      setConnected(statusResult?.connected || false);
      setDeviceInfo(statusResult?.device_info || {});

      if (statusResult?.config?.id) {
        setActiveConnectionId(statusResult.config.id);
      }
    } catch (e) {
      // ignore
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const showMessage = (type: string, text: string) => {
    setMessage({ type, text });
    setTimeout(() => setMessage(null), 3000);
  };

  const handleConnect = async (conn: ConnectionItem) => {
    setLoading(true);
    try {
      const result = await plugin.onCommand("connect", { id: conn.id });
      if (result?.success) {
        setActiveConnectionId(conn.id);
        setConnected(true);
        showMessage("success", t("connect_success"));
      } else {
        showMessage("error", result?.message || t("connect_failed"));
      }
    } catch (e: any) {
      showMessage("error", e.message || t("connect_failed"));
    } finally {
      setLoading(false);
      fetchData();
    }
  };

  const handleDisconnect = async () => {
    setLoading(true);
    try {
      await plugin.onCommand("disconnect", {});
      setConnected(false);
      setActiveConnectionId(null);
      setDeviceInfo({});
      showMessage("success", t("disconnect_success"));
    } catch (e) {
      // ignore
    } finally {
      setLoading(false);
      fetchData();
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm(t("delete_confirm") + "\n" + t("delete_confirm_description"))) {
      return;
    }

    if (activeConnectionId === id) {
      await handleDisconnect();
    }

    try {
      await plugin.onCommand("delete_connection", { id });
      showMessage("success", t("delete_success"));
    } catch (e) {
      showMessage("error", t("save_failed"));
    } finally {
      fetchData();
    }
  };

  const handleSave = async (data: Record<string, any>) => {
    try {
      await plugin.onCommand("save_connection", data);
      showMessage("success", t("save_success"));
      setShowForm(false);
      setEditingId(null);
      fetchData();
    } catch (e) {
      showMessage("error", t("save_failed"));
    }
  };

  const handleTest = async (data: Record<string, any>) => {
    setTesting(true);
    try {
      const result = await plugin.onCommand("test_connection", data);
      if (result?.success) {
        showMessage("success", t("test_success"));
      } else {
        showMessage("error", result?.message || t("test_failed"));
      }
    } catch (e: any) {
      showMessage("error", e.message || t("test_failed"));
    } finally {
      setTesting(false);
    }
  };

  const handleRefreshDevice = async () => {
    setRefreshingDevice(true);
    try {
      const result = await plugin.onCommand("device_info", {});
      setDeviceInfo(result || {});
    } catch (e) {
      // ignore
    } finally {
      setRefreshingDevice(false);
    }
  };

  const handleUpdateWorkingDir = async (id: string) => {
    if (!newWorkingDir) return;
    try {
      await plugin.onCommand("update_working_dir", { id, working_dir: newWorkingDir });
      showMessage("success", t("working_dir_updated"));
      setEditingWorkingDir(null);
      fetchData();
    } catch (e) {
      showMessage("error", t("save_failed"));
    }
  };

  const isActiveConnection = (id: string) => connected && activeConnectionId === id;

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h2 style={styles.title}>{t("connection_manager")}</h2>
        <button
          style={styles.addBtn}
          onClick={() => {
            setEditingId(null);
            setShowForm(true);
          }}
        >
          + {t("new_connection")}
        </button>
      </div>

      {message && (
        <div
          style={{
            ...styles.message,
            background: message.type === "success" ? "rgba(82,196,26,0.1)" : "rgba(255,77,79,0.1)",
            color: message.type === "success" ? "#52c41a" : "#ff4d4f",
            borderColor: message.type === "success" ? "#52c41a" : "#ff4d4f",
          }}
        >
          {message.text}
        </div>
      )}

      {showForm && (
        <div style={styles.formPanel}>
          <ConnectionForm
            plugin={plugin}
            initialData={editingId ? connections.find((c) => c.id === editingId) : undefined}
            jumpHosts={jumpHosts}
            onSave={handleSave}
            onCancel={() => {
              setShowForm(false);
              setEditingId(null);
            }}
            onTest={handleTest}
            testing={testing}
          />
        </div>
      )}

      {connections.length === 0 ? (
        <div style={styles.empty}>{t("no_data")}</div>
      ) : (
        <div style={styles.list}>
          {connections.map((conn) => (
            <div
              key={conn.id}
              style={{
                ...styles.card,
                ...(isActiveConnection(conn.id) ? styles.cardActive : {}),
              }}
            >
              <div style={styles.cardHeader}>
                <div style={styles.cardInfo}>
                  <span style={styles.cardName}>{conn.name}</span>
                  <span style={styles.cardHost}>
                    {conn.username}@{conn.host}:{conn.port}
                  </span>
                  {conn.jump_host_id && (
                    <span style={styles.jumpBadge}>
                      {t("jump_host")}: {jumpHosts.find((j) => j.id === conn.jump_host_id)?.name || conn.jump_host_id}
                    </span>
                  )}
                </div>
                <div style={styles.cardActions}>
                  {isActiveConnection(conn.id) ? (
                    <button
                      style={styles.switchBtnActive}
                      onClick={handleDisconnect}
                      disabled={loading}
                    >
                      {t("disconnect")}
                    </button>
                  ) : (
                    <button
                      style={styles.switchBtn}
                      onClick={() => handleConnect(conn)}
                      disabled={loading}
                    >
                      {t("connect")}
                    </button>
                  )}
                  <button
                    style={styles.editBtn}
                    onClick={() => {
                      setEditingId(conn.id);
                      setShowForm(true);
                    }}
                  >
                    {t("edit")}
                  </button>
                  <button
                    style={styles.deleteBtn}
                    onClick={() => handleDelete(conn.id)}
                  >
                    {t("delete")}
                  </button>
                </div>
              </div>

              {isActiveConnection(conn.id) && (
                <div style={styles.workingDirRow}>
                  {editingWorkingDir === conn.id ? (
                    <div style={styles.workingDirEdit}>
                      <input
                        style={styles.workingDirInput}
                        type="text"
                        value={newWorkingDir}
                        onChange={(e) => setNewWorkingDir(e.target.value)}
                        placeholder={t("working_dir_placeholder")}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") handleUpdateWorkingDir(conn.id);
                          if (e.key === "Escape") setEditingWorkingDir(null);
                        }}
                      />
                      <button
                        style={styles.workingDirSaveBtn}
                        onClick={() => handleUpdateWorkingDir(conn.id)}
                      >
                        {t("save")}
                      </button>
                      <button
                        style={styles.workingDirCancelBtn}
                        onClick={() => setEditingWorkingDir(null)}
                      >
                        {t("cancel")}
                      </button>
                    </div>
                  ) : (
                    <div style={styles.workingDirDisplay}>
                      <span style={styles.workingDirLabel}>📁</span>
                      <span style={styles.workingDirValue}>
                        {conn.working_dir && conn.working_dir !== "~"
                          ? conn.working_dir
                          : t("working_dir_empty")}
                      </span>
                      <button
                        style={styles.workingDirEditBtn}
                        onClick={() => {
                          setEditingWorkingDir(conn.id);
                          setNewWorkingDir(conn.working_dir || "~");
                        }}
                      >
                        {t("edit")}
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {connected && Object.keys(deviceInfo).length > 0 && (
        <DeviceInfo
          deviceInfo={deviceInfo}
          onRefresh={handleRefreshDevice}
          loading={refreshingDevice}
        />
      )}
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  container: {
    padding: "16px",
    maxWidth: "700px",
    margin: "0 auto",
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "16px",
  },
  title: {
    margin: 0,
    fontSize: "18px",
    fontWeight: 600,
    color: "#e0e0e0",
  },
  addBtn: {
    padding: "6px 14px",
    fontSize: "13px",
    border: "none",
    borderRadius: "4px",
    background: "#1890ff",
    color: "#fff",
    cursor: "pointer",
  },
  message: {
    padding: "8px 12px",
    borderRadius: "4px",
    fontSize: "12px",
    marginBottom: "12px",
    border: "1px solid",
  },
  formPanel: {
    background: "rgba(255,255,255,0.04)",
    borderRadius: "8px",
    padding: "16px",
    marginBottom: "16px",
    border: "1px solid #333",
  },
  empty: {
    textAlign: "center",
    color: "#666",
    padding: "32px 0",
    fontSize: "14px",
  },
  list: {
    display: "flex",
    flexDirection: "column",
    gap: "8px",
  },
  card: {
    background: "rgba(255,255,255,0.04)",
    borderRadius: "8px",
    padding: "12px",
    border: "1px solid #333",
    transition: "border-color 0.2s",
  },
  cardActive: {
    borderColor: "#52c41a",
  },
  cardHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: "8px",
  },
  cardInfo: {
    display: "flex",
    flexDirection: "column",
    gap: "2px",
  },
  cardName: {
    fontSize: "14px",
    fontWeight: 600,
    color: "#e0e0e0",
  },
  cardHost: {
    fontSize: "12px",
    color: "#888",
  },
  jumpBadge: {
    fontSize: "11px",
    color: "#69c0ff",
    background: "rgba(24, 144, 255, 0.1)",
    padding: "1px 6px",
    borderRadius: "3px",
    display: "inline-block",
    width: "fit-content",
  },
  cardActions: {
    display: "flex",
    gap: "6px",
    alignItems: "center",
  },
  switchBtn: {
    padding: "4px 12px",
    fontSize: "12px",
    border: "1px solid #52c41a",
    borderRadius: "4px",
    background: "transparent",
    color: "#52c41a",
    cursor: "pointer",
  },
  switchBtnActive: {
    padding: "4px 12px",
    fontSize: "12px",
    border: "1px solid #ff4d4f",
    borderRadius: "4px",
    background: "transparent",
    color: "#ff4d4f",
    cursor: "pointer",
  },
  editBtn: {
    padding: "4px 8px",
    fontSize: "12px",
    border: "1px solid #555",
    borderRadius: "4px",
    background: "transparent",
    color: "#aaa",
    cursor: "pointer",
  },
  deleteBtn: {
    padding: "4px 8px",
    fontSize: "12px",
    border: "1px solid #ff4d4f",
    borderRadius: "4px",
    background: "transparent",
    color: "#ff4d4f",
    cursor: "pointer",
  },
  workingDirRow: {
    marginTop: "8px",
    paddingTop: "8px",
    borderTop: "1px solid #333",
  },
  workingDirDisplay: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },
  workingDirLabel: {
    fontSize: "12px",
  },
  workingDirValue: {
    fontSize: "12px",
    color: "#aaa",
    flex: 1,
  },
  workingDirEditBtn: {
    padding: "2px 8px",
    fontSize: "11px",
    border: "1px solid #555",
    borderRadius: "3px",
    background: "transparent",
    color: "#888",
    cursor: "pointer",
  },
  workingDirEdit: {
    display: "flex",
    gap: "6px",
    alignItems: "center",
  },
  workingDirInput: {
    flex: 1,
    padding: "4px 8px",
    fontSize: "12px",
    border: "1px solid #444",
    borderRadius: "4px",
    background: "rgba(255,255,255,0.06)",
    color: "#e0e0e0",
    outline: "none",
  },
  workingDirSaveBtn: {
    padding: "3px 10px",
    fontSize: "11px",
    border: "none",
    borderRadius: "3px",
    background: "#1890ff",
    color: "#fff",
    cursor: "pointer",
  },
  workingDirCancelBtn: {
    padding: "3px 10px",
    fontSize: "11px",
    border: "1px solid #555",
    borderRadius: "3px",
    background: "transparent",
    color: "#aaa",
    cursor: "pointer",
  },
};

export default ConnectionManager;