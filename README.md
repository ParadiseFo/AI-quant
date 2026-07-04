# AI-quant · 中芯国际 A/H 对比看板

基于 Tushare / 公开行情数据的中芯国际 A 股（688981.SH）与港股（0981.HK）近一年行情对比分析。

## 在线浏览

**https://paradisefo.github.io/AI-quant/**

首次部署需在 GitHub 仓库 **Settings → Pages → Build and deployment** 中，将 Source 设为 **Deploy from a branch**，Branch 选 **gh-pages** / **root**，保存即可。

## 本地运行

```bash
python fetch_data.py
python build_dashboard.py
# 打开 index.html
```

## 目录说明

| 文件 | 说明 |
|------|------|
| `index.html` | 静态看板（GitHub Pages 入口） |
| `data/` | 本地 CSV 数据 |
| `fetch_data.py` | 从 Tushare 拉取 A/H 数据 |
| `build_dashboard.py` | 生成 HTML 看板 |
