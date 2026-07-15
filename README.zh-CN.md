<div align="center">

# 📰 x-article-fetch

**用你自己的登录态,在命令行读取 X(Twitter)长文的完整正文*和*文内图片。**

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Playwright-Chromium-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/)
[![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Linux-lightgrey)]()

[English](README.md) · **简体中文**

</div>

---

## 为什么需要它

X 的长文(Article)对未登录客户端**不下发正文**。这是**鉴权**墙,不是 JavaScript 渲染问题——所以拿任何无头浏览器去开链接,都只会被弹回登录页。正文和文内图片只有在**登录之后**才会返回。

`x-article-fetch` 用干净的办法解决:把**你自己的** X 会话 cookie 载入 Playwright 无头浏览器,页面就以「你」的身份渲染,再抽取全文、把每张文内图按原分辨率下载下来。

## 特性

- 📄 **完整正文** —— 不是截断的预览卡片。
- 🖼️ **文内图片取原图**(`name=orig`),落地到本地。
- 🔗 **智能链接处理** —— 给推文链接或长文链接都行,自动跟进长文卡片。
- 🧩 **cookie 格式灵活** —— Cookie-Editor 导出 JSON、Playwright `storage_state`、Netscape `cookies.txt` 都认,自动识别。
- 📸 每次运行附**整页截图** + `meta.json` 清单。
- 🔒 **令牌只留本地** —— 会话 token 绝不进 git。

## 工作原理

```
你的 X cookie ──► Playwright(无头 Chromium,以你的身份登录)
                        │
                        ▼
          打开链接 → 跟进长文卡片 → 滚动触发懒加载
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
   article.txt       images/         page.png
    (完整正文)     (文内原图)       (整页截图)
```

## 环境要求

- Python 3.9+
- macOS 或 Linux
- 一个已登录的 X 账号(你提供它的会话 cookie)

## 安装

```bash
git clone https://github.com/<you>/x-article-fetch.git
cd x-article-fetch
bash setup.sh          # 建 .venv,装 Playwright + Chromium
```

## 获取你的 X cookie

工具需要你登录态里的两个会话 cookie:**`auth_token`** 和 **`ct0`**。存到 `secrets/x_cookies.json`(该路径已被 git 忽略)。

### 方法 A —— Cookie-Editor 扩展(推荐)

1. 装 [**Cookie-Editor**](https://cookie-editor.com/) 扩展(Chrome / Edge / Firefox 都有)。
2. 登录着打开 **x.com**,点开 Cookie-Editor 图标。会看到该站的 cookie 列表——含 `auth_token` 和 `ct0`:

   <div align="center">
     <img src="assets/cookie-editor.png" alt="Cookie-Editor 显示 x.com 的 cookie 列表" width="360">
   </div>

3. 点底部的 **Export(导出)** 按钮(右下角图标)→ **Export as JSON**。所有 cookie 会复制到剪贴板。
4. 粘贴进 `secrets/x_cookies.json`。

搞定——导出已经包含 `auth_token` 这类 `httpOnly` cookie,不会漏。

### 方法 B —— 浏览器开发者工具(F12)(免扩展)

1. 登录着打开 **x.com**。
2. 按 **F12**(macOS:**⌥⌘I**)打开开发者工具。
3. 进 **Application** 标签(Chrome/Edge)或 **Storage** 标签(Firefox)→ 左侧 **Cookies** → `https://x.com`。
4. 找到 **`auth_token`** 和 **`ct0`**,分别复制它们的 **Value(值)**。
   > ⚠️ 别在 Console 里用 `document.cookie` —— 它读不到 `auth_token` 这种 `httpOnly` cookie。
5. 用下面的模板建 `secrets/x_cookies.json`,把你的值填进去:

   ```json
   [
     { "name": "auth_token", "value": "粘贴_AUTH_TOKEN", "domain": ".x.com", "path": "/", "secure": true,  "httpOnly": true },
     { "name": "ct0",        "value": "粘贴_CT0",        "domain": ".x.com", "path": "/", "secure": true,  "httpOnly": false }
   ]
   ```

## 用法

```bash
# 推文链接 —— 自动跟进长文卡片
.venv/bin/python scripts/xfetch.py "https://x.com/gsivulka/status/2077070925154161101"

# 也可给全文地址,或普通推文
.venv/bin/python scripts/xfetch.py "https://x.com/i/article/2075263689125400576"
```

**参数**

| 选项 | 默认 | 含义 |
|---|---|---|
| `--cookies 路径` | `secrets/x_cookies.json` | 使用的 cookie 文件 |
| `--out 目录` | `out/` | 输出目录 |
| `--headful` | 关 | 显示浏览器窗口(调试用) |

## 产物(在 `out/`)

| 文件 | 内容 |
|---|---|
| `article.txt` | 标题 + 完整正文 |
| `images/` | 文内图片(尽量取原分辨率) |
| `page.png` | 整页截图 |
| `meta.json` | 标题、最终 URL、图片清单 |

## 排错

| 现象 | 原因 / 解决 |
|---|---|
| 被弹回登录 / 正文为空 | cookie 无效或过期。重新导出,确认 `auth_token` + `ct0` 存在且是当前会话。X 会话会过期,过一阵要重导。 |
| `auth_token 缺失` 警告 | 导出没带上 `httpOnly` cookie。用 Cookie-Editor 的 **Export as JSON**,别用 `document.cookie`。 |
| 0 张图 | 该帖可能本就没有文内图;或选择器变了 —— 看 `page.png` 确认页面确实加载到了。 |

## 安全

你的 cookie 是**活的登录令牌 —— 当密码看待。**

- 只存在本地 `secrets/`,该目录已被 **git 忽略**,永不提交。
- 工具不打印它的值,除了发给 X 本身外不发往任何地方。
- 不用了可以直接删掉 `secrets/x_cookies.json`。

## 免责声明

仅用于抓取**你有权访问**的内容,用的是**你自己**的会话。不用于批量爬取、绕过验证码或自动登录。请遵守 X 的服务条款。
