#!/usr/bin/env python3
"""用登录态无头抓取 X(Twitter)推文 / 长文全文 + 文内图片。

用法:
    python3 scripts/xfetch.py <URL> [--cookies 路径] [--out 目录] [--headful]

<URL> 可以是普通推文(/status/...)或长文卡片。若是带长文卡片的推文,脚本会
自动跟进到 /i/article/... 读全文。

--cookies 默认 secrets/x_cookies.json,支持三种格式,自动识别:
    - Playwright storage_state.json   ({"cookies":[...], "origins":[...]})
    - Cookie-Editor / EditThisCookie 导出的 JSON 数组
    - Netscape cookies.txt

产物(默认 out/):
    article.txt  正文
    images/      文内图片(尽量原图)
    page.png     整页截图
    meta.json    标题/URL/图片清单
"""
import sys, os, json, re, argparse, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_COOKIES = ROOT / "secrets" / "x_cookies.json"
DEFAULT_OUT = ROOT / "out"

SAMESITE = {"no_restriction": "None", "unspecified": "Lax", "lax": "Lax",
            "strict": "Strict", "none": "None", None: "Lax", "": "Lax"}


def load_cookies(path):
    path = pathlib.Path(path)
    if not path.exists():
        sys.exit(f"[x] 找不到 cookie 文件: {path}\n    把导出的 cookie 存到这里再跑一次。")
    txt = path.read_text(encoding="utf-8", errors="replace").strip()

    # Netscape cookies.txt
    if not txt.startswith(("{", "[")):
        cookies = []
        for line in txt.splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            p = line.split("\t")
            if len(p) >= 7:
                cookies.append({"domain": p[0], "path": p[2], "secure": p[3] == "TRUE",
                                "expires": float(p[4]) if p[4] else -1,
                                "name": p[5], "value": p[6],
                                "httpOnly": False, "sameSite": "Lax"})
        return {"cookies": cookies, "origins": []}

    data = json.loads(txt)

    # 已是 storage_state
    if isinstance(data, dict) and "cookies" in data:
        for c in data["cookies"]:
            c.setdefault("path", "/")
            c["sameSite"] = SAMESITE.get(str(c.get("sameSite", "Lax")).lower(), "Lax")
            if "expires" not in c:
                c["expires"] = c.pop("expirationDate", -1) or -1
        data.setdefault("origins", [])
        return data

    # Cookie-Editor / EditThisCookie 数组
    if isinstance(data, list):
        cookies = []
        for c in data:
            cookies.append({
                "name": c["name"], "value": c["value"],
                "domain": c.get("domain", ".x.com"), "path": c.get("path", "/"),
                "expires": float(c.get("expirationDate", c.get("expires", -1)) or -1),
                "httpOnly": bool(c.get("httpOnly", False)),
                "secure": bool(c.get("secure", True)),
                "sameSite": SAMESITE.get(str(c.get("sameSite", "Lax")).lower(), "Lax"),
            })
        return {"cookies": cookies, "origins": []}

    sys.exit("[x] 无法识别的 cookie 文件格式")


def extract(page):
    title = ""
    for sel in ["h1", '[data-testid="twitterArticleTitle"]']:
        try:
            if page.locator(sel).count():
                title = page.locator(sel).first.inner_text().strip()
                if title:
                    break
        except Exception:
            pass

    body = ""
    for sel in ['[data-testid="twitterArticleRichTextView"]',
                'article[data-testid="tweet"]', "article", "main"]:
        try:
            loc = page.locator(sel)
            if loc.count():
                t = loc.first.inner_text()
                if len(t) > len(body):
                    body = t
        except Exception:
            pass
    return title, body


def collect_images(page):
    imgs = page.eval_on_selector_all("img", """els => els.map(e => ({
        src: e.currentSrc || e.src, alt: e.alt || '',
        w: e.naturalWidth, h: e.naturalHeight}))""")
    media, seen = [], set()
    for im in imgs:
        s = im.get("src") or ""
        if any(k in s for k in ("twimg.com/media", "twimg.com/article", "/article_image")):
            key = re.sub(r"[?&]name=\w+", "", s)
            if key not in seen:
                seen.add(key)
                media.append(im)
    if not media:  # 兜底:任何较大的 twimg 图
        for im in imgs:
            if "pbs.twimg.com" in (im.get("src") or "") and (im.get("w") or 0) >= 300:
                media.append(im)
    return media


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--cookies", default=str(DEFAULT_COOKIES))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--headful", action="store_true", help="显示浏览器窗口(调试用)")
    args = ap.parse_args()

    state = load_cookies(args.cookies)
    names = {c["name"] for c in state["cookies"]}
    print(f"[i] 载入 {len(state['cookies'])} 个 cookie；"
          f"auth_token={'✓' if 'auth_token' in names else '✗ 缺失'} "
          f"ct0={'✓' if 'ct0' in names else '✗ 缺失'}")
    if "auth_token" not in names:
        print("[!] 警告:没有 auth_token,几乎肯定读不到登录内容。")

    out = pathlib.Path(args.out)
    img_dir = out / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    tmp_state = out / "_state.json"
    tmp_state.write_text(json.dumps(state))

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not args.headful)
        ctx = browser.new_context(
            storage_state=str(tmp_state),
            viewport={"width": 1280, "height": 2000},
            user_agent=("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/126.0 Safari/537.36"))
        page = ctx.new_page()

        print(f"[i] 打开 {args.url}")
        page.goto(args.url, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(3500)
        if "login" in page.url or "onboarding" in page.url:
            sys.exit("[x] 被重定向到登录页 —— cookie 无效/过期(多半缺 auth_token 或 ct0)。")

        # 若是推文且含长文卡片,跟进到全文。
        # 卡片链接有两种形态:/i/article/<文章id> 或 /<user>/article/<推文id>,
        # 且会混入 .../article/<id>/media/<id> 这类子链接,只取基础文章链接。
        if "/article/" not in page.url:
            try:
                href = page.evaluate("""() => {
                    const re = /^\\/(i|[^/]+)\\/article\\/\\d+$/;
                    for (const a of document.querySelectorAll('a[href*="/article/"]')) {
                        const h = a.getAttribute('href');
                        if (h && re.test(h)) return h;
                    }
                    return null;
                }""")
                if href:
                    print(f"[i] 检测到长文卡片,跟进 {href}")
                    page.goto("https://x.com" + href, wait_until="domcontentloaded",
                              timeout=45000)
                    page.wait_for_timeout(3500)
            except Exception as e:
                print(f"[!] 跟进长文卡片失败,按当前页抓取: {e}")

        for _ in range(14):  # 滚动触发懒加载
            page.mouse.wheel(0, 1600)
            page.wait_for_timeout(500)
        page.wait_for_timeout(1200)

        title, body = extract(page)
        media = collect_images(page)

        (out / "article.txt").write_text(
            f"# {title}\n\nURL: {page.url}\n\n{body}\n", encoding="utf-8")
        page.screenshot(path=str(out / "page.png"), full_page=True)

        saved = []
        for i, im in enumerate(media, 1):
            s = im["src"]
            hi = re.sub(r"name=\w+", "name=orig", s) if "name=" in s else s
            try:
                r = ctx.request.get(hi)
                if not r.ok:
                    r = ctx.request.get(s)
                ct = r.headers.get("content-type", "")
                ext = ".png" if "png" in ct else ".webp" if "webp" in ct else ".jpg"
                fp = img_dir / f"img{i:02d}{ext}"
                fp.write_bytes(r.body())
                saved.append({"file": fp.name, "src": hi, "alt": im.get("alt", ""),
                              "w": im.get("w"), "h": im.get("h")})
            except Exception as e:
                print(f"[!] 图 {i} 下载失败: {e}")

        json.dump({"title": title, "url": page.url, "text_chars": len(body),
                   "images": saved}, open(out / "meta.json", "w"),
                  ensure_ascii=False, indent=2)
        tmp_state.unlink(missing_ok=True)
        browser.close()

    print(f"\n[✓] 标题: {title or '(未识别)'}")
    print(f"[✓] 正文字数: {len(body)}")
    print(f"[✓] 图片: {len(saved)} 张 -> {img_dir}")
    print(f"[✓] 正文: {out/'article.txt'}  截图: {out/'page.png'}")
    print("\n===== 正文预览(前 600 字) =====")
    print(body[:600])


if __name__ == "__main__":
    main()
