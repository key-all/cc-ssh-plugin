// =============================================================================
// CC SSH Plugin - Frontend Entry Point (index.ts)
// =============================================================================
// QwenPaw 2.x 插件前端入口模块
// 此模块被 Webpack 打包为 ui/dist/index.js，作为 QwenPaw 框架加载前端的入口。
//
// 关键发现: 平台传入的 container 由平台 React 管理，插件不能直接操作其 DOM
//  (appendChild / innerHTML / ReactDOM.render 均会导致 removeChild 错误)。
//  正确做法: 返回 React 元素，让平台 React 自行渲染到 container 中。
//
// 外部依赖:
//   React / ReactDOM - 由平台通过 webpack externals 提供
// =============================================================================

import React from "react";
import App from "./App";
import StatusBar from "./components/StatusBar";

/**
 * QwenPaw 前端插件接口
 *
 * 平台调用 renderManager / renderStatusBar 时传入 container，
 * 插件应返回 React 元素（而非自行渲染到 container），
 * 平台会负责将返回的元素渲染到对应位置。
 */
export interface CCSSHPluginFrontend {
  renderManager: (container: HTMLElement, plugin: any) => React.ReactElement;
  renderStatusBar: (container: HTMLElement, plugin: any) => React.ReactElement;
  version: string;
}

const frontend: CCSSHPluginFrontend = {
  version: "0.1.0",

  renderManager(_container: HTMLElement, plugin: any) {
    return React.createElement(App, { plugin });
  },

  renderStatusBar(_container: HTMLElement, plugin: any) {
    return React.createElement(StatusBar, { plugin });
  },
};

export default frontend;