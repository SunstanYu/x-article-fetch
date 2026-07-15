<div align="center">

# 📰 x-article-fetch

**Read full X (Twitter) Articles — body text *and* inline images — from your terminal, using your own logged-in session.**

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Playwright-Chromium-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/)
[![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Linux-lightgrey)]()

**English** · [简体中文](README.zh-CN.md)

</div>

---

## Why this exists

X long-form **Articles** don't ship their body to logged-out clients. This is an **authentication** wall, not a JavaScript-rendering problem — so pointing *any* headless browser at the URL just bounces you to the login page. The article text and its inline images are only served **after** you're signed in.

`x-article-fetch` solves it the clean way: it loads **your own** X session cookies into a Playwright headless browser, so the page renders as *you* — then it extracts the full text and downloads every inline image at original resolution.

## Features

- 📄 **Full article body** — not the truncated preview card.
- 🖼️ **Inline images at original resolution** (`name=orig`), saved to disk.
- 🔗 **Smart URL handling** — give it a tweet link *or* an article link; it follows the article card automatically.
- 🧩 **Flexible cookie input** — Cookie-Editor JSON, Playwright `storage_state`, or Netscape `cookies.txt`; auto-detected.
- 📸 **Full-page screenshot** + `meta.json` manifest for every run.
- 🔒 **Secrets stay local** — your session token never touches git.

## How it works

```
your X cookies ──► Playwright (headless Chromium, logged in as you)
                          │
                          ▼
            navigate → follow article card → scroll to lazy-load
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
     article.txt       images/         page.png
     (full body)   (orig-res inline)  (full-page)
```

## Requirements

- Python 3.9+
- macOS or Linux
- A logged-in X account (you supply its session cookies)

## Installation

```bash
git clone https://github.com/<you>/x-article-fetch.git
cd x-article-fetch
bash setup.sh          # creates .venv, installs Playwright + Chromium
```

## Getting your X cookies

The tool needs two session cookies from your logged-in X account: **`auth_token`** and **`ct0`**. Save them to `secrets/x_cookies.json` (this path is git-ignored).

### Method A — Cookie-Editor extension *(recommended)*

1. Install the [**Cookie-Editor**](https://cookie-editor.com/) extension (Chrome / Edge / Firefox).
2. Open **x.com** while logged in, then click the Cookie-Editor icon. You'll see the cookie list for the site — including `auth_token` and `ct0`:

   <div align="center">
     <img src="assets/cookie-editor.png" alt="Cookie-Editor showing the x.com cookie list" width="360">
   </div>

3. Click the **Export** button (bottom-right icon) → **Export as JSON**. This copies all cookies to your clipboard.
4. Paste into `secrets/x_cookies.json`.

Done — the export already includes `httpOnly` cookies like `auth_token`, so nothing is missing.

### Method B — Browser DevTools (F12) *(no extension)*

1. Open **x.com** while logged in.
2. Press **F12** (macOS: **⌥⌘I**) to open DevTools.
3. Go to **Application** tab (Chrome/Edge) or **Storage** tab (Firefox) → left sidebar **Cookies** → `https://x.com`.
4. Find **`auth_token`** and **`ct0`**, and copy each **Value**.
   > ⚠️ Don't use `document.cookie` in the Console — it can't read `httpOnly` cookies like `auth_token`.
5. Create `secrets/x_cookies.json` from this template, pasting your values:

   ```json
   [
     { "name": "auth_token", "value": "PASTE_AUTH_TOKEN", "domain": ".x.com", "path": "/", "secure": true,  "httpOnly": true },
     { "name": "ct0",        "value": "PASTE_CT0",        "domain": ".x.com", "path": "/", "secure": true,  "httpOnly": false }
   ]
   ```

## Usage

```bash
# A tweet link — the article card is followed automatically
.venv/bin/python scripts/xfetch.py "https://x.com/gsivulka/status/2077070925154161101"

# Or a direct article link, or a plain tweet
.venv/bin/python scripts/xfetch.py "https://x.com/i/article/2075263689125400576"
```

**Options**

| Flag | Default | Meaning |
|---|---|---|
| `--cookies PATH` | `secrets/x_cookies.json` | Cookie file to use |
| `--out DIR` | `out/` | Output directory |
| `--headful` | off | Show the browser window (debugging) |

## Output (in `out/`)

| File | Contents |
|---|---|
| `article.txt` | Title + full body text |
| `images/` | Inline images (original resolution when available) |
| `page.png` | Full-page screenshot |
| `meta.json` | Title, final URL, image manifest |

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Redirected to login / empty body | Cookies invalid or expired. Re-export; make sure `auth_token` + `ct0` are present and current. X sessions expire — re-export periodically. |
| `auth_token missing` warning | Export didn't include `httpOnly` cookies. Use Cookie-Editor's **Export as JSON** (not `document.cookie`). |
| 0 images | The post may have no inline images, or a selector changed — check `page.png` to confirm the page loaded. |

## Security

Your cookies are **live login tokens — treat them like a password.**

- They live only in local `secrets/`, which is **git-ignored** and never committed.
- The tool never prints their values and never sends them anywhere except to X itself.
- Delete `secrets/x_cookies.json` when you're done if you like.

## Disclaimer

For fetching content **you have the right to access**, using **your own** session. Not for bulk scraping, CAPTCHA bypass, or automated login. Respect X's Terms of Service.
