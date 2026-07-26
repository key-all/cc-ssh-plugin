// =============================================================================
// CC SSH Plugin - ConnectionForm Component (ConnectionForm.tsx)
// =============================================================================
// 连接配置表单（新建/编辑）
// 用于创建和编辑 SSH 连接配置的表单组件。
//
// 表单字段:
//   - 配置名称（必填）
//   - 主机地址 + 端口（必填）
//   - 用户名（必填，默认 root）
//   - 密码（可选，编辑时不填表示保留原密码）
//   - SSH 私钥路径（可选，与密码二选一）
//   - 私钥口令（可选，仅当填写私钥路径时显示）
//   - 跳板机（可选，从已保存的跳板机列表中选择）
//   - 默认工作目录（可选，默认 ~）
//
// 操作:
//   - 保存: 提交表单数据到后端 save_connection 命令
//   - 测试连接: 使用当前表单参数测试 SSH 连接（不保存配置）
//   - 取消: 关闭表单
// =============================================================================

import React, { useState, useEffect } from "react";
import { t } from "../i18n";

interface ConnectionFormProps {
  /** QwenPaw 框架注入的插件 API 对象 */
  plugin: any;
  /** 编辑模式下的初始数据（新建时为 undefined） */
  initialData?: Record<string, any>;
  /** 已保存的跳板机列表 */
  jumpHosts: Array<Record<string, any>>;
  /** 保存回调 */
  onSave: (data: Record<string, any>) => void;
  /** 取消回调 */
  onCancel: () => void;
  /** 测试连接回调 */
  onTest: (data: Record<string, any>) => void;
  /** 是否正在测试连接 */
  testing: boolean;
}

const ConnectionForm: React.FC<ConnectionFormProps> = ({
  plugin,
  initialData,
  jumpHosts,
  onSave,
  onCancel,
  onTest,
  testing,
}) => {
  const isEdit = !!initialData?.id;

  const [form, setForm] = useState({
    name: initialData?.name || "",
    host: initialData?.host || "",
    port: initialData?.port || 22,
    username: initialData?.username || "root",
    password: "",
    key_path: initialData?.key_path || "",
    key_passphrase: "",
    jump_host_id: initialData?.jump_host_id || "",
    working_dir: initialData?.working_dir || "~",
    has_existing_password: initialData?.has_password || false,
    has_existing_key_passphrase: initialData?.has_key_passphrase || false,
  });

  const handleChange = (field: string, value: any) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const data: Record<string, any> = {
      name: form.name,
      host: form.host,
      port: form.port,
      username: form.username,
      key_path: form.key_path,
      jump_host_id: form.jump_host_id || null,
      working_dir: form.working_dir,
    };

    if (initialData?.id) {
      data.id = initialData.id;
    }

    // 只有填写了新密码才传递
    if (form.password) {
      data.password = form.password;
    }
    if (form.key_passphrase) {
      data.key_passphrase = form.key_passphrase;
    }

    onSave(data);
  };

  const handleTest = () => {
    const data: Record<string, any> = {
      host: form.host,
      port: form.port,
      username: form.username,
      key_path: form.key_path,
    };

    if (form.password) data.password = form.password;
    if (form.key_passphrase) data.key_passphrase = form.key_passphrase;

    // 跳板机
    if (form.jump_host_id) {
      const jumpHost = jumpHosts.find((j) => j.id === form.jump_host_id);
      if (jumpHost) {
        data.jump_host = jumpHost.host;
        data.jump_port = jumpHost.port || 22;
        data.jump_username = jumpHost.username;
      }
    }

    onTest(data);
  };

  return (
    <form onSubmit={handleSubmit} style={styles.form}>
      <h3 style={styles.formTitle}>
        {isEdit ? t("edit_connection") : t("new_connection")}
      </h3>

      <FormField label={t("connection_name")} required>
        <input
          style={styles.input}
          type="text"
          value={form.name}
          onChange={(e) => handleChange("name", e.target.value)}
          placeholder={t("connection_name_placeholder")}
          required
        />
      </FormField>

      <div style={styles.row}>
        <FormField label={t("host")} required style={{ flex: 1 }}>
          <input
            style={styles.input}
            type="text"
            value={form.host}
            onChange={(e) => handleChange("host", e.target.value)}
            placeholder={t("host_placeholder")}
            required
          />
        </FormField>
        <FormField label={t("port")} style={{ width: "80px" }}>
          <input
            style={styles.input}
            type="number"
            value={form.port}
            onChange={(e) => handleChange("port", parseInt(e.target.value) || 22)}
            min={1}
            max={65535}
          />
        </FormField>
      </div>

      <FormField label={t("username")} required>
        <input
          style={styles.input}
          type="text"
          value={form.username}
          onChange={(e) => handleChange("username", e.target.value)}
          required
        />
      </FormField>

      <FormField label={t("password")}>
        <div style={styles.passwordWrapper}>
          <input
            style={styles.input}
            type="password"
            value={form.password}
            onChange={(e) => handleChange("password", e.target.value)}
            placeholder={form.has_existing_password ? t("password_set") : t("password_placeholder")}
          />
          {form.has_existing_password && !form.password && (
            <span style={styles.setBadge}>{t("password_set")}</span>
          )}
        </div>
      </FormField>

      <FormField label={t("key_path")}>
        <input
          style={styles.input}
          type="text"
          value={form.key_path}
          onChange={(e) => handleChange("key_path", e.target.value)}
          placeholder={t("key_path_placeholder")}
        />
      </FormField>

      {form.key_path && (
        <FormField label={t("key_passphrase")}>
          <div style={styles.passwordWrapper}>
            <input
              style={styles.input}
              type="password"
              value={form.key_passphrase}
              onChange={(e) => handleChange("key_passphrase", e.target.value)}
              placeholder={form.has_existing_key_passphrase ? t("key_passphrase_set") : ""}
            />
            {form.has_existing_key_passphrase && !form.key_passphrase && (
              <span style={styles.setBadge}>{t("key_passphrase_set")}</span>
            )}
          </div>
        </FormField>
      )}

      <FormField label={t("jump_host")}>
        <select
          style={styles.select}
          value={form.jump_host_id}
          onChange={(e) => handleChange("jump_host_id", e.target.value)}
        >
          <option value="">{t("jump_host_none")}</option>
          {jumpHosts.map((jh) => (
            <option key={jh.id} value={jh.id}>
              {jh.name} ({jh.host})
            </option>
          ))}
        </select>
      </FormField>

      <FormField label={t("working_dir")}>
        <input
          style={styles.input}
          type="text"
          value={form.working_dir}
          onChange={(e) => handleChange("working_dir", e.target.value)}
          placeholder={t("working_dir_placeholder")}
        />
      </FormField>

      <div style={styles.actions}>
        <button
          type="button"
          style={styles.testBtn}
          onClick={handleTest}
          disabled={testing || !form.host}
        >
          {testing ? t("loading") : t("test_connection")}
        </button>
        <div style={styles.rightActions}>
          <button type="button" style={styles.cancelBtn} onClick={onCancel}>
            {t("cancel")}
          </button>
          <button type="submit" style={styles.saveBtn}>
            {t("save")}
          </button>
        </div>
      </div>
    </form>
  );
};

const FormField: React.FC<{
  label: string;
  required?: boolean;
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({ label, required, children, style }) => (
  <div style={{ ...styles.field, ...style }}>
    <label style={styles.fieldLabel}>
      {label}
      {required && <span style={styles.required}>*</span>}
    </label>
    {children}
  </div>
);

const styles: Record<string, React.CSSProperties> = {
  form: {
    display: "flex",
    flexDirection: "column",
    gap: "12px",
  },
  formTitle: {
    margin: 0,
    fontSize: "15px",
    fontWeight: 600,
    color: "#e0e0e0",
    marginBottom: "4px",
  },
  row: {
    display: "flex",
    gap: "12px",
    alignItems: "flex-end",
  },
  field: {
    display: "flex",
    flexDirection: "column",
    gap: "4px",
  },
  fieldLabel: {
    fontSize: "12px",
    color: "#888",
    fontWeight: 500,
  },
  required: {
    color: "#ff4d4f",
    marginLeft: "2px",
  },
  input: {
    padding: "6px 10px",
    fontSize: "13px",
    border: "1px solid #444",
    borderRadius: "4px",
    background: "rgba(255, 255, 255, 0.06)",
    color: "#e0e0e0",
    outline: "none",
    width: "100%",
    boxSizing: "border-box",
  },
  select: {
    padding: "6px 10px",
    fontSize: "13px",
    border: "1px solid #444",
    borderRadius: "4px",
    background: "rgba(255, 255, 255, 0.06)",
    color: "#e0e0e0",
    outline: "none",
    width: "100%",
    boxSizing: "border-box",
  },
  passwordWrapper: {
    position: "relative",
    display: "flex",
    alignItems: "center",
  },
  setBadge: {
    position: "absolute",
    right: "8px",
    fontSize: "11px",
    color: "#52c41a",
    background: "rgba(82, 196, 26, 0.1)",
    padding: "1px 6px",
    borderRadius: "3px",
  },
  actions: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: "8px",
    gap: "8px",
  },
  rightActions: {
    display: "flex",
    gap: "8px",
  },
  testBtn: {
    padding: "6px 14px",
    fontSize: "12px",
    border: "1px solid #1890ff",
    borderRadius: "4px",
    background: "transparent",
    color: "#1890ff",
    cursor: "pointer",
  },
  cancelBtn: {
    padding: "6px 14px",
    fontSize: "12px",
    border: "1px solid #555",
    borderRadius: "4px",
    background: "transparent",
    color: "#aaa",
    cursor: "pointer",
  },
  saveBtn: {
    padding: "6px 14px",
    fontSize: "12px",
    border: "none",
    borderRadius: "4px",
    background: "#1890ff",
    color: "#fff",
    cursor: "pointer",
  },
};

export default ConnectionForm;