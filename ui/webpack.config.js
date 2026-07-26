// =============================================================================
// CC SSH Plugin - Webpack Configuration
// =============================================================================
// 前端构建配置，将 TypeScript/React 源码打包为单个 UMD 格式的 JS 文件。
//
// 构建产物: ui/dist/index.js
// 输出格式: UMD（兼容 CommonJS、AMD 和全局变量）
// 全局变量名: CCSSHPlugin
//
// React 策略:
//   React 作为外部依赖（由平台提供），不打包进 bundle。
//   插件返回 React 元素（React.createElement）让平台自行渲染，
//   不直接操作 DOM，避免与平台 React 树冲突。
//
// 构建命令: npm run build  (等同于 npx webpack --mode production)
// =============================================================================

const path = require("path");

module.exports = {
  entry: "./src/index.ts",
  output: {
    path: path.resolve(__dirname, "dist"),
    filename: "index.js",
    library: "CCSSHPlugin",
    libraryTarget: "umd",
    globalObject: "this",
  },
  resolve: {
    extensions: [".ts", ".tsx", ".js", ".jsx"],
  },
  module: {
    rules: [
      {
        test: /\.tsx?$/,
        use: "ts-loader",
        exclude: /node_modules/,
      },
      {
        test: /\.css$/,
        use: ["style-loader", "css-loader"],
      },
    ],
  },
  /** React 由平台提供，不打包 */
  externals: {
    react: "React",
    "react-dom": "ReactDOM",
  },
};