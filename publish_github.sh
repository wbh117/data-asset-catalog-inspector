#!/usr/bin/env bash
# 一键发布到 GitHub Pages —— 202364117-吴博涵 题目A
set -e
REPO_NAME="data-asset-catalog-inspector"
OWNER="wbh117"
echo "== 准备站点根目录 =="
SITE="_site_publish"
rm -rf "$SITE"
mkdir -p "$SITE"
cp "03_应用/index.html" "$SITE/index.html"
cp -r "01_数据" "02_分析" "03_应用" "04_报告" "06_过程" "07_图表" "README.md" "AI使用记录.md" "$SITE/" 2>/dev/null || true
cd "$SITE"
git init -b main
git add -A
git commit -m "题目A 企业数据资产目录与质量巡检助手 - 202364117 吴博涵" || true
git branch -M main
git remote add origin "https://github.com/${OWNER}/${REPO_NAME}.git" 2>/dev/null ||   git remote set-url origin "https://github.com/${OWNER}/${REPO_NAME}.git"
echo "== 推送 =="
git push -u origin main
echo "== 完成：到 Settings → Pages 选择 main / root 启用 =="
echo "访问：https://${OWNER}.github.io/${REPO_NAME}/"
