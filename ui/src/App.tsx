// =============================================================================
// CC SSH Plugin - App Component (App.tsx)
// =============================================================================
// 主应用根组件
// 负责:
//   1. 根据 QwenPaw 框架语言设置自动切换界面语言（中/英）
//   2. 加载并渲染连接管理主页面（ConnectionManager）
//
// 渲染流程:
//   1. 组件挂载时调用 plugin.getLanguage() 获取框架语言
//   2. 调用 setLanguage() 设置国际化语言
//   3. 设置 ready=true 后渲染 ConnectionManager
// =============================================================================

import React, { useState, useEffect } from "react";
import { setLanguage } from "./i18n";
import ConnectionManager from "./components/ConnectionManager";

interface AppProps {
  /** QwenPaw 框架注入的插件 API 对象 */
  plugin: any;
}

const App: React.FC<AppProps> = ({ plugin }) => {
  const [ready, setReady] = useState(false);

  useEffect(() => {
    // 根据 QwenPaw 语言设置自动切换界面语言
    const initLanguage = async () => {
      try {
        if (plugin.getLanguage) {
          const lang = await plugin.getLanguage();
          if (lang === "en" || lang === "zh") {
            setLanguage(lang);
          } else if (lang && lang.startsWith("zh")) {
            setLanguage("zh");
          } else {
            setLanguage("en");
          }
        }
      } catch (e) {
        // 默认使用中文
        setLanguage("zh");
      } finally {
        setReady(true);
      }
    };

    initLanguage();
  }, [plugin]);

  if (!ready) {
    return (
      <div style={{ padding: "16px", color: "#888", textAlign: "center" }}>
        Loading...
      </div>
    );
  }

  return <ConnectionManager plugin={plugin} />;
};

export default App;