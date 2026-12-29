"""ทดสอบ 3 ระดับของ kungrc.dev: หน้ารวมผลงาน (/) และหน้าติดตั้งเฟิร์มแวร์ (/firmware/)

รันทั้งหมด:  python tests/test_site.py        (ต้องมี playwright และ Google Chrome)
รันกับเว็บจริงหลังขึ้น:  python tests/test_site.py https://kungrc.dev/
"""
import functools, http.server, json, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = (ROOT / "index.html").read_text(encoding="utf-8")
EN = (ROOT / "en.html").read_text(encoding="utf-8")
CSS = (ROOT / "home.css").read_text(encoding="utf-8")
FW = (ROOT / "firmware/index.html").read_text(encoding="utf-8")
PROJECTS = "vario lap boat cnc rotary hud checker lipo hour".split()
MANIFESTS = "vario laptimer boat cnc rotary hud checker lipo hour".split()
fails = []


def check(name, ok, detail=""):
    print(("  ผ่าน    " if ok else "  ไม่ผ่าน  ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        fails.append(name)


def unit():
    print("Unit")
    for page, base, html in (("หน้าแรก", ROOT, HOME + CSS), ("หน้าอังกฤษ", ROOT, EN + CSS), ("หน้าติดตั้ง", ROOT / "firmware", FW)):
        refs = set(re.findall(r'(?:src|href|manifest)="(?!https?:|mailto:|data:|#)([^"#]+)', html)) | {
            u for u in re.findall(r"url\([\"']?([^)\"']+)[\"']?\)", html) if not u.startswith("data:")}
        bad = [r for r in refs if not (base / r).resolve().exists()]
        check(f"{page}: ไฟล์ที่อ้างมีจริงครบ {len(refs)} รายการ", refs and not bad, bad)
        ids = re.findall(r'\sid="([^"]+)"', html)
        check(f"{page}: id ไม่ซ้ำ", len(ids) == len(set(ids)))
    check("หน้าแรกลิงก์ครบ 9 เฟิร์มแวร์ และปลายทางมี id จริง",
          re.findall(r'href="firmware/#(\w+)"', HOME) and
          set(re.findall(r'href="firmware/#(\w+)"', HOME)) == set(PROJECTS) and
          all(f'id="{p}"' in FW for p in PROJECTS))
    imgs = re.findall(r"<img [^>]+>", HOME)
    check(f"รูป {len(imgs)} รูปมีคำอธิบายครบ", imgs and all(re.search(r'alt="[^"]{8,}"', i) for i in imgs))
    meta = [p.name for p in (ROOT / "img").iterdir() if re.search(rb"Exif\0\0|EXIF[\s\S]{4}|<x:xmpmeta", p.read_bytes())]
    check("รูปไม่มีข้อมูลแฝง (EXIF/GPS)", not meta, meta)
    check("ไม่มีอีเมลบนหน้าแรก", not re.search(r"@gmail", HOME, re.I))
    check("เครดิต by KungRC ใช้สีแบรนด์", "by <b>Kung<i>RC</i></b>" in HOME and "--brand: #ff8c00" in CSS)
    shape = lambda h: re.findall(r'(?:href|src)="([^"]+)"', h.split("</nav>")[1].replace("ax12/en.html", "ax12/"))
    check("สองภาษามีผลงานและลิงก์ชุดเดียวกัน", shape(HOME) == shape(EN))
    check("หน้าอังกฤษไม่มีข้อความไทยตกค้าง", re.findall(r"[\u0e00-\u0e7f]+", EN) == ["ไทย"])
    for m in MANIFESTS:
        d = json.loads((ROOT / f"manifest_{m}.json").read_text(encoding="utf-8"))
        parts = [p["path"] for b in d["builds"] for p in b["parts"]]
        check(f"manifest_{m}: ไฟล์เฟิร์มแวร์อยู่ที่เดิม", all((ROOT / p).exists() for p in parts), parts)
    check("CNAME ยังเป็น kungrc.dev", (ROOT / "CNAME").read_text().strip() == "kungrc.dev")


def status(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Chrome/140"})
    for _ in range(8):   # เน็ตบางเส้นทางไป Cloudflare ถูกตัดแบบสุ่ม ลองซ้ำเฉพาะกรณีต่อไม่ติด ไม่ใช่กรณีเว็บตอบผิด
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
        except OSError as e:
            err = repr(e)
            time.sleep(1)
    return err


def sit(base, ctx):
    print("SIT")
    links = sorted(set(re.findall(r'<a [^>]*href="(https://[^"]+)"', HOME + EN)))
    with ThreadPoolExecutor(8) as ex:
        for u, s in zip(links, ex.map(status, links)):
            check(f"ลิงก์ตอบ 200: {u}", s == 200, s)
    page = ctx.new_page()
    errors, missing, bins = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("response", lambda r: r.status >= 400 and missing.append(r.url))
    page.goto(base + "firmware/", wait_until="networkidle")
    for pre, m in zip("vario lap boat cnc rotary hud chk lipo hour".split(), MANIFESTS):
        want = "v" + json.loads((ROOT / f"manifest_{m}.json").read_text(encoding="utf-8"))["version"]
        got = page.text_content(f"#{pre}Ver")
        check(f"หน้าติดตั้งแสดงรุ่น {m} {want}", got == want, got)
    r = page.evaluate("""() => [...document.querySelectorAll('esp-web-install-button')].map(b => new URL(b.getAttribute('manifest'), location).href)""")
    check("ปุ่มติดตั้ง 9 ปุ่มชี้ manifest ที่รากเว็บ", len(r) == 9 and all(re.fullmatch(re.escape(base) + r"manifest_\w+\.json", u) for u in r), r)
    check("ตัวติดตั้ง ESP Web Tools โหลดสำเร็จ", page.evaluate("!!customElements.get('esp-web-install-button')"))
    check("หน้าติดตั้งไม่มี error และไฟล์หาย", not errors and not missing, errors + missing)
    for h in ("pinout", "shop", "case"):
        page.goto("about:blank")
        page.goto(base + "#" + h)
        page.wait_for_url("**/firmware/#" + h, timeout=8000)
        check(f"ลิงก์เก่า /#{h} พาไปหน้าติดตั้ง", True)
    page.evaluate("navigator.serviceWorker.ready.then(() => true)")
    page.goto(base, wait_until="networkidle")
    page.wait_for_function("navigator.serviceWorker.controller")
    ctx.set_offline(True)
    page.goto(base + "firmware/")
    check("ตัดเน็ตแล้วหน้าติดตั้งยังเปิดได้", "ติดตั้งเฟิร์มแวร์" in page.inner_text("h1"))
    page.goto(base)
    check("ตัดเน็ตแล้วหน้าแรกยังเปิดได้", "RC" in page.inner_text("h1"))
    page.goto(base + "en.html")
    check("ตัดเน็ตแล้วหน้าอังกฤษยังเปิดได้ พร้อมหน้าตาครบ", "makers" in page.inner_text("h1") and page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(16, 19, 24)")
    ctx.set_offline(False)
    page.close()


def uat(base, browser, shots):
    print("UAT")
    for name, w, h in (("มือถือ", 375, 812), ("แท็บเล็ต", 820, 1180), ("คอม", 1440, 900)):
        ctx = browser.new_context(viewport={"width": w, "height": h}, service_workers="block")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: r.status >= 400 and errors.append(r.url))
        page.goto(base, wait_until="networkidle")
        for y in range(0, page.evaluate("document.body.scrollHeight"), h):   # ให้รูป lazy โหลดครบ
            page.evaluate(f"scrollTo({{top:{y},behavior:'instant'}})")
            page.wait_for_timeout(120)
        page.wait_for_load_state("networkidle")
        broken = page.evaluate("[...document.images].filter(i => !i.naturalWidth).map(i => i.src)")
        check(f"{name}: รูปขึ้นครบ ไม่มี error", not broken and not errors, broken + errors)
        over = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        check(f"{name}: หน้าไม่ล้นจอด้านข้าง", over <= 0, over)
        if shots:
            page.evaluate("scrollTo({top:0,behavior:'instant'})")
            page.screenshot(path=f"{shots}/home_{w}.png", full_page=True)
        box = page.get_by_role("link", name="ติดตั้งเฟิร์มแวร์ CYD").bounding_box()
        check(f"{name}: เห็นปุ่มติดตั้งโดยไม่ต้องเลื่อน", box["y"] + box["height"] <= h, box)
        page.get_by_role("link", name="ติดตั้งเฟิร์มแวร์ CYD").click()
        page.wait_for_url("**/firmware/")
        check(f"{name}: กดแล้วเจอปุ่มติดตั้ง Lap Timer", page.locator("#lapBtn .inst").is_visible())
        page.get_by_role("link", name="KungRC หน้าแรก").click()
        page.wait_for_url(base)
        page.get_by_role("link", name="Engine Hour").click()
        page.wait_for_url("**/firmware/#hour")
        page.wait_for_timeout(900)
        top = page.locator("#hour").bounding_box()["y"]
        check(f"{name}: เลือก Engine Hour แล้วเลื่อนไปถูกแถว", -5 <= top < h, top)
        page.goto(base)
        page.get_by_role("link", name="English").click()
        page.wait_for_url("**/en.html")
        page.wait_for_load_state("networkidle")
        over = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        check(f"{name}: สลับเป็นอังกฤษแล้วไม่ล้นจอ", over <= 0 and "makers" in page.inner_text("h1"), over)
        box = page.get_by_role("link", name="Install CYD firmware").bounding_box()
        check(f"{name}: หน้าอังกฤษเห็นปุ่มติดตั้งโดยไม่ต้องเลื่อน", box["y"] + box["height"] <= h, box)
        if shots:
            page.evaluate("document.querySelectorAll('img').forEach(i => i.loading = 'eager')")
            page.wait_for_load_state("networkidle")
            page.screenshot(path=f"{shots}/en_{w}.png", full_page=True)
        page.get_by_role("link", name="ไทย").click()
        page.wait_for_url(base)
        check(f"{name}: สลับกลับเป็นไทยได้", "เมกเกอร์" in page.inner_text("h1"))
        ctx.close()


def main():
    from playwright.sync_api import sync_playwright
    args = [a for a in sys.argv[1:]]
    base = next((a for a in args if a.startswith("http")), None)
    shots = next((a for a in args if not a.startswith("http")), None)
    unit()
    if not base:
        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(ROOT)))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_port}/"
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome")
        sit(base, b.new_context())
        uat(base, b, shots)
        b.close()
    print(f"\nไม่ผ่าน {len(fails)} ข้อ" if fails else "\nผ่านทั้งหมด")
    sys.exit(bool(fails))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
