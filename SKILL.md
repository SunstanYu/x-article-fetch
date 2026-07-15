---
name: x-article-fetch
description: >
  用已登录的 X(Twitter)会话,无头抓取推文/长文(Article)的全文正文和文内图片。
  X 的长文正文锁在登录墙后,未登录只能看到预览;本 skill 用用户导出的 cookie 带上
  登录态,用 Playwright 无头浏览器读到全文并下载图片。当用户给出一个 x.com / twitter.com
  链接,说"抓这条推文全文""读这篇 X 长文""把这条 X 的图也下下来"等类似请求时使用。
---

# X Article Fetch Skill

X 的长文(Article)和部分内容对未登录客户端不下发正文——问题是**鉴权**,不是渲染,
所以换任何无头浏览器都读不到。本 skill 的解法:带上用户自己的 X 登录会话(cookie),
用 Playwright 以登录用户身份加载页面,再抽正文 + 下图。

## 前置条件

1. **装依赖**(只需一次):
   ```bash
   bash setup.sh
   ```
   会建 `.venv/` 并安装 Playwright + Chromium。

2. **放登录 cookie**:把从浏览器导出的 X cookie 存到 `secrets/x_cookies.json`。
   三种格式都认(脚本自动识别):
   - Cookie-Editor / EditThisCookie 扩展导出的 JSON 数组(最省事)
   - Playwright `storage_state.json`
   - Netscape `cookies.txt`

   关键是要含 `auth_token` 和 `ct0` 两个 cookie——它们是登录令牌。
   `secrets/` 已被 `.gitignore` 排除,不会进 git。

## 用法

```bash
.venv/bin/python scripts/xfetch.py "<X链接>"
```

例:
```bash
# 长文卡片链接:自动跟进到 /i/article/... 读全文
.venv/bin/python scripts/xfetch.py "https://x.com/gsivulka/status/2077070925154161101"

# 也可直接给全文地址,或普通推文
.venv/bin/python scripts/xfetch.py "https://x.com/i/article/2075263689125400576"
```

参数:
- `--cookies 路径`:换用别的 cookie 文件(默认 `secrets/x_cookies.json`)
- `--out 目录`:换输出目录(默认 `out/`)
- `--headful`:显示浏览器窗口,调试用

## 产物(默认 `out/`)

| 文件 | 内容 |
|---|---|
| `article.txt` | 标题 + 正文全文 |
| `images/` | 文内图片(尽量取 `name=orig` 原图) |
| `page.png` | 整页截图 |
| `meta.json` | 标题 / 最终 URL / 图片清单 |

## 排错

- **被重定向到登录页 / 读不到正文**:cookie 无效或过期。重新导出一份,重点确认
  `auth_token`、`ct0` 存在且是当前会话的。X 会话会过期,过一阵要重导。
- **图片 0 张**:该推文可能本就没有文内图;或选择器变了,看 `page.png` 确认页面确实加载到了。
- **`auth_token 缺失` 警告**:导出时没带上 httpOnly cookie。用 Cookie-Editor 的
  "Export as JSON" 会带全,别用 `document.cookie`(拿不到 httpOnly)。

## 重要原则

1. **cookie 是登录令牌,当密码看待**:只存在本地 `secrets/`,永不 commit、永不打印其值、
   永不发到外部。跑完若不再用,可删 `secrets/x_cookies.json`。
2. 只抓用户**自己有权访问**的内容,用的是用户自己的会话。不做批量爬取、不绕验证码、
   不自动登录(那是脆弱且违反平台反自动化的做法)。
3. 抓取结果按事实呈现;抓不到就如实说被登录墙挡了,别编内容。
