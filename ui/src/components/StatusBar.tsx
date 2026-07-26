// =============================================================================
// CC SSH Plugin - StatusBar Component (StatusBar.tsx)
// =============================================================================
// Web 端头部 SSH 状态栏组件
// 在 QwenPaw Web 界面顶部显示 SSH 连接状态，提供快速查看和操作入口。
//
// 功能:
//   - 显示连接状态指示器（绿点=已连接，灰点=未连接）
//   - 显示设备摘要信息（系统名称）
//   - 显示网络延迟（颜色编码: 绿<50ms, 黄<150ms, 红>=150ms）
//   - 显示当前工作目录
//   - 连接/断开操作按钮
//   - 自动每 5 秒刷新状态
//   - 连接断开时显示重连按钮
// =============================================================================

import React, { useEffect, useState } from "react";
import { t } from "../i18n";

interface StatusBarProps {
  /** QwenPaw 框架注入的插件 API 对象 */
  plugin: any;
}

interface SSHStatus {
  connected: boolean;
  device_info: Record<string, any>;
  latency_ms: number;
  failure_count: number;
  working_dir: string;
}

const StatusBar: React.FC<StatusBarProps> = ({ plugin }) => {
  const [status, setStatus] = useState<SSHStatus>({
    connected: false,
    device_info: {},
    latency_ms: -1,
    failure_count: 0,
    working_dir: "",
  });
  const [loading, setLoading] = useState(false);

  const fetchStatus = async () => {
    try {
      const result = await plugin.onCommand("status", {});
      setStatus({
        connected: result.connected || false,
        device_info: result.device_info || {},
        latency_ms: result.latency_ms ?? -1,
        failure_count: result.failure_count || 0,
        working_dir: result.working_dir || "",
      });
    } catch (e) {
      // ignore
    }
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleReconnect = async () => {
    setLoading(true);
    try {
      await plugin.onCommand("reconnect", {});
      await fetchStatus();
    } finally {
      setLoading(false);
    }
  };

  const handleToggleConnection = async () => {
    setLoading(true);
    try {
      if (status.connected) {
        await plugin.onCommand("disconnect", {});
      }
      await fetchStatus();
    } finally {
      setLoading(false);
    }
  };

  const getLatencyColor = (ms: number): string => {
    if (ms < 0) return "#999";
    if (ms < 50) return "#52c41a";
    if (ms < 150) return "#faad14";
    return "#ff4d4f";
  };

  const deviceSummary = status.device_info?.system
    ? status.device_info.system.split(" ")[0] || "Unknown"
    : "";

  const statusDotStyle: React.CSSProperties = {
    width: "8px",
    height: "8px",
    borderRadius: "50%",
    background: status.connected ? "#52c41a" : "#d9d9d9",
    flexShrink: 0,
  };

  return (
    <div style={styles.container}>
      <div style={statusDotStyle} />
      <div style={styles.info}>
        <span style={styles.title}>{t("status_bar_title")}</span>
        {status.connected ? (
          <div style={styles.details}>
            <span style={styles.deviceSummary}>{deviceSummary}</span>
            {status.latency_ms >= 0 && (
              <span
                style={{ ...styles.latency, color: getLatencyColor(status.latency_ms) }}
              >
                {status.latency_ms.toFixed(0)} {t("latency_unit")}
              </span>
            )}
            {status.working_dir && status.working_dir !== "~" && (
              <span style={styles.workingDir}>{status.working_dir}</span>
            )}
          </div>
        ) : (
          <span style={styles.notConnected}>
            {status.failure_count > 0
              ? t("reconnecting_prompt")
              : t("not_connected")}
          </span>
        )}
      </div>
      {status.connected ? (
        <button
          style={styles.disconnectBtn}
          onClick={handleToggleConnection}
          disabled={loading}
          title={t("disconnect")}
        >
          {t("disconnect")}
        </button>
      ) : status.failure_count > 0 ? (
        <button
          style={styles.reconnectBtn}
          onClick={handleReconnect}
          disabled={loading}
        >
          {loading ? t("connecting") : t("reconnect")}
        </button>
      ) : (
        <span style={styles.hint}>{t("click_to_manage")}</span>
      )}
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  container: {
    display: "flex",
    alignItems: "center",
    gap: "8px",
    padding: "4px 12px",
    borderRadius: "6px",
    background: "rgba(255, 255, 255, 0.08)",
    cursor: "pointer",
    transition: "background 0.2s",
    minWidth: "180px",
  },
  info: {
    display: "flex",
    flexDirection: "column",
    flex: 1,
    minWidth: 0,
  },
  title: {
    fontSize: "12px",
    fontWeight: 600,
    color: "#e0e0e0",
  },
  details: {
    display: "flex",
    gap: "6px",
    alignItems: "center",
    flexWrap: "wrap",
  },
  deviceSummary: {
    fontSize: "11px",
    color: "#a0a0a0",
    maxWidth: "100px",
    overflow: "hidden",
    textOverflow: "ellipsis",
    whiteSpace: "nowrap",
  },
  latency: {
    fontSize: "11px",
    fontWeight: 500,
  },
  workingDir: {
    fontSize: "10px",
    color: "#888",
    maxWidth: "80px",
    overflow: "hidden",
    textOverflow: "ellipsis",
    whiteSpace: "nowrap",
  },
  notConnected: {
    fontSize: "11px",
    color: "#888",
  },
  disconnectBtn: {
    padding: "2px 8px",
    fontSize: "11px",
    border: "1px solid #ff4d4f",
    borderRadius: "4px",
    background: "transparent",
    color: "#ff4d4f",
    cursor: "pointer",
  },
  reconnectBtn: {
    padding: "2px 8px",
    fontSize: "11px",
    border: "1px solid #1890ff",
    borderRadius: "4px",
    background: "transparent",
    color: "#1890ff",
    cursor: "pointer",
  },
  hint: {
    fontSize: "10px",
    color: "#666",
    whiteSpace: "nowrap",
  },
};

export default StatusBar;