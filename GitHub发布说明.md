# GitHub 发布说明

本项目已具备发布条件，应用为**纯静态单文件 HTML**，可直接托管在 GitHub Pages。

## 当前可访问链接（已验证可登录）
- **在线演示**：https://data-quality-inspector-30201.app.workbuddy.host/?sharecode=DZU2JHTS7N
- 演示账号：`wbh117`　演示密码：`202364117`

## GitHub 目标（需仓库写权限或 PAT）
- 仓库地址：`https://github.com/wbh117/data-asset-catalog-inspector`（公开）
- Pages 地址：`https://wbh117.github.io/data-asset-catalog-inspector/`

## 方式一：由 WorkBuddy 自动发布（推荐）
在 GitHub 连接**重新授权并具备写权限**后，对助手说：
> 现在重新授权 GitHub，然后把当前交付包发布到仓库 data-asset-catalog-inspector，启用 Pages 并验证登录。

助手会完成：建仓 → 上传全部源码与资料 → 启用 Pages → 浏览器验证登录。

## 方式二：手动发布（无需等待授权）

1. 打开 https://github.com/new ，按如下填写：
   - Repository name：`data-asset-catalog-inspector`
   - 选择 **Public**
   - 勾选 **Add a README file**
   - 点击 Create repository

2. 在本机打开 Git Bash，执行（把括号内容替换为实际路径）：
   ```bash
   cd (本项目交付目录)
   bash publish_github.sh
   ```
   脚本会把 `03_应用/index.html` 作为站点首页，连同源码、数据、报告一并提交并推送到 `origin/main`。

3. 在仓库页面进入 **Settings → Pages**：
   - Source 选择 **Deploy from a branch**
   - Branch 选择 **main**，文件夹选择 **/ (root)**，Save

4. 等待 1–2 分钟，访问 https://wbh117.github.io/data-asset-catalog-inspector/ ，
   用账号 `wbh117` / 密码 `202364117` 登录验证。

## 常见问题
- 推送时要求登录：使用 GitHub 账号 `wbh117` 与 **Personal Access Token**（需 `repo` 权限）作为密码。
- 页面 404：确认 Pages 的 Source 为 `main / root`，且仓库根有 `index.html`。
- 中文乱码：所有文件已使用 UTF-8 编码，HTML 内含 `<meta charset="utf-8">`。
