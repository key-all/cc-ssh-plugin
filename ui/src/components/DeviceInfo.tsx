// =============================================================================
// CC SSH Plugin - DeviceInfo Component (DeviceInfo.tsx)
// =============================================================================
// 远端设备信息展示组件
// 在连接成功后显示目标设备的系统信息、硬件配置和已安装工具。
//
// 展示内容:
//   - 系统信息: uname -a 输出
//   - CPU: 型号 + 核心数
//   - 内存: 总量 + 可用量
//   - 磁盘: 总量 + 使用率
//   - 运行时间: uptime 输出
//   - 已安装工具: 以标签形式展示检测到的开发工具
//     (python3, python, node, npm, go, gcc, g++, make, git, docker, kubectl)
//
// 操作:
//   - 刷新: 重新执行设备信息采集脚本
// =============================================================================

import React from "react";
import { t } from "../i18n";

interface DeviceInfoProps {
  /** 设备信息数据（由后端 _collect_device_info 采集） */
  deviceInfo: Record<string, any>;
  /** 刷新按钮点击回调 */
  onRefresh: () => void;
  /** 是否正在刷新 */
  loading: boolean;
}

const DeviceInfo: React.FC<DeviceInfoProps> = ({ deviceInfo, onRefresh, loading }) => {
  if (!deviceInfo || Object.keys(deviceInfo).length === 0) {
    return null;
  }

  const tools = deviceInfo.tools || {};
  const installedTools = Object.entries(tools)
    .filter(([_, installed]) => installed)
    .map(([name]) => name);

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h4 style={styles.title}>{t("device_info")}</h4>
        <button
          style={styles.refreshBtn}
          onClick={onRefresh}
          disabled={loading}
        >
          {loading ? "..." : t("refresh_device_info")}
        </button>
      </div>

      <div style={styles.grid}>
        {deviceInfo.system && (
          <InfoRow label={t("system")} value={deviceInfo.system} />
        )}
        {deviceInfo.cpu_model && (
          <InfoRow label={t("cpu")} value={`${deviceInfo.cpu_model} (${deviceInfo.cpu_cores || "?"} cores)`} />
        )}
        {deviceInfo.memory_total && (
          <InfoRow
            label={t("memory")}
            value={`${deviceInfo.memory_total} (${deviceInfo.memory_available || "?"} available)`}
          />
        )}
        {deviceInfo.disk_total && (
          <InfoRow
            label={t("disk")}
            value={`${deviceInfo.disk_total} (${deviceInfo.disk_usage || "?"} used)`}
          />
        )}
        {deviceInfo.uptime && (
          <InfoRow label={t("uptime")} value={deviceInfo.uptime} />
        )}
      </div>

      {installedTools.length > 0 && (
        <div style={styles.toolsSection}>
          <span style={styles.toolsLabel}>{t("tools")}:</span>
          <div style={styles.toolsList}>
            {installedTools.map((tool) => (
              <span key={tool} style={styles.toolTag}>
                {tool}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

const InfoRow: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div style={styles.infoRow}>
    <span style={styles.label}>{label}</span>
    <span style={styles.value}>{value}</span>
  </div>
);

const styles: Record<string, React.CSSProperties> = {
  container: {
    background: "rgba(255, 255, 255, 0.04)",
    borderRadius: "8px",
    padding: "12px",
    marginTop: "12px",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "8px",
  },
  title: {
    margin: 0,
    fontSize: "13px",
    fontWeight: 600,
    color: "#d0d0d0",
  },
  refreshBtn: {
    padding: "2px 8px",
    fontSize: "11px",
    border: "1px solid #444",
    borderRadius: "4px",
    background: "transparent",
    color: "#aaa",
    cursor: "pointer",
  },
  grid: {
    display: "flex",
    flexDirection: "column",
    gap: "4px",
  },
  infoRow: {
    display: "flex",
    gap: "8px",
    fontSize: "12px",
  },
  label: {
    color: "#888",
    minWidth: "60px",
    flexShrink: 0,
  },
  value: {
    color: "#ccc",
    wordBreak: "break-all",
  },
  toolsSection: {
    marginTop: "8px",
    display: "flex",
    alignItems: "flex-start",
    gap: "6px",
  },
  toolsLabel: {
    fontSize: "12px",
    color: "#888",
    flexShrink: 0,
  },
  toolsList: {
    display: "flex",
    flexWrap: "wrap",
    gap: "4px",
  },
  toolTag: {
    padding: "1px 6px",
    fontSize: "11px",
    background: "rgba(24, 144, 255, 0.15)",
    color: "#69c0ff",
    borderRadius: "3px",
  },
};

export default DeviceInfo;