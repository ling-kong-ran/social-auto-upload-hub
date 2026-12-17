# social-auto-upload-hub

基于开源项目 [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) 深度整合的 **多平台视频一键分发 Web 应用**，专为独立游戏开发者与多平台内容创作者设计。

将上游最新的 `sau` 主线引擎接入现代化 Vue 3 Web 后台，开箱即用，支持 **多项目模板、多账号矩阵、UTM 追踪链接自动拼接、本地素材在线预览、实时终端日志与运行时目录隔离（不污染 C 盘）**。

---

## 核心特性

- **四平台 Web 一键分发**：支持 **B 站（Bilibili）**、**YouTube**、**抖音（Douyin）**、**小红书（Xiaohongshu）** 独立或并行上传；同时完整保留上游 `sau` CLI 的全部 18 个平台能力。
- **多项目 / 多游戏模板**：自由新建、保存、切换不同项目模板（各自独立记忆推广落地页链接、UTM 活动名、本地宣传片扫描目录与四平台默认文案）。
- **多账号矩阵管理**：每个平台可配置多个账号标识（如 `studio_main` 工作室主号、`game_off` 游戏官号），实时读取凭证显示 `已登录 / 未登录` 状态。
- **自动 UTM 链接拼接**：可按平台自动在简介末尾追加 `?utm_source=bilibili|youtube|douyin|xiaohongshu&utm_medium=video&utm_campaign=...`，直接对接 Steamworks UTM 分析或网站统计。
- **素材管理 & 发布历史**：自动扫描上传目录与各项目目录中的视频和封面图，支持弹窗在线预览、一键带入发布页；所有发布/登录任务与日志持久化保存在本地。
- **运行时全量隔离到项目目录**：`biliup`、Chromium 浏览器及 YouTube 持久化配置默认全部存放于项目内 `.runtime/`，避免占用系统 C 盘。

---

## 快速开始（Windows 一键部署）

### 环境要求
- Windows 10 / 11
- [uv](https://docs.astral.sh/uv/)（用于自动创建 Python 3.11 虚拟环境）
- [Node.js 18+](https://nodejs.org/)
- 系统自带 Microsoft Edge（用于 YouTube Google 登录与抖音 H.264 硬解，无需额外安装浏览器）

### 1. 克隆仓库
```powershell
git clone https://github.com/ling-kong-ran/social-auto-upload-hub.git
cd social-auto-upload-hub
```

### 2. 一键初始化（安装 Python / 前端 / Chromium 依赖）
双击运行根目录的 **`setup-win.cmd`**（或在终端执行 `.\setup-win.cmd`）：
- 自动创建 `.venv`（Python 3.11）并安装后端及 `sau` CLI 依赖；
- 自动下载 Chromium 到当前目录 `.runtime\ms-playwright\`；
- 自动复制 `conf.example.py` 为 `conf.py` 并初始化数据库；
- 自动安装 `sau_frontend` 前端依赖。

> 如需在 `conf.py` 中指定下载好的 Chromium 路径，可将 `LOCAL_CHROME_PATH` 设为你的 `.runtime/ms-playwright/chromium-*/chrome-win64/chrome.exe`。

### 3. 一键启动 Web 界面
双击运行 **`start-local.cmd`**，会自动拉起：
- 后端 API：`http://127.0.0.1:5409`
- 前端 Web 界面：**`http://127.0.0.1:5173`**

---

## 使用说明

1. **账号授权**：进入「多平台一键发布」或「账号管理」，为各平台选择/新建账号名，点击 **「扫码/登录」**：
   - **B 站**：弹出独立终端显示二维码（同时生成 `qrcode.png`），首次使用会自动拉取 `biliup.exe` 到 `.runtime/biliup/`；
   - **YouTube**：如在国内网络环境，请先在 YouTube 卡片底部填写本地代理（如 `http://127.0.0.1:7890`）点保存，再点「扫码/登录」，会打开 Edge 持久化配置完成 Google 登录；
   - **抖音 / 小红书**：弹出可见浏览器窗口完成扫码登录。
2. **创建项目模板**：点击顶部 **「新建项目」**，填入你的游戏/项目名、商店链接、本地视频扫描目录；调整好四平台默认文案与绑定账号后点 **「保存当前为模板」**。
3. **一键发布**：选择视频与可选封面图，勾选要发布的平台，点击 **「一键发布」**，右侧终端会实时滚动输出进度日志（支持随时点「停止」中止任务）。
4. **全 18 平台 CLI**：除 Web 界面外，也可直接调用 `.venv\Scripts\sau.exe --help` 使用上游支持的全部 18 个平台（微信视频号、快手、知乎、微博、Facebook、Instagram 等）。

---

## 隐私与安全说明

本仓库 `.gitignore` 已默认忽略所有敏感文件与大体积运行时，克隆后可放心使用：
- `cookies/`、`cookiesFile/`（各平台登录凭证）
- `conf.py`（个人代理与本地路径配置）
- `.runtime/`（浏览器二进制、Edge 登录配置、`biliup`）
- `db/*.db`、`db/hub_*.json`（本地项目模板、账号列表与任务日志）
- `videoFile/`（上传的视频与封面素材）

---

## 致谢与许可

本项目基于 [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) 构建并沿用其开源许可证（详见 [LICENSE](./LICENSE)）。上游详细 CLI 与各平台文档见 [docs/](./docs/)。
