"""ทดสอบ 3 ระดับของ kungrc.dev: หน้ารวมผลงาน (/) และหน้าติดตั้งเฟิร์มแวร์ (/firmware/)

รันทั้งหมด:  python tests/test_site.py        (ต้องมี playwright และ Google Chrome)
รันกับเว็บจริงหลังขึ้น:  python tests/test_site.py https://kungrc.dev/
"""
import functools, http.server, json, re, sys, threading, time, urllib.error, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = (ROOT / "index.html").read_text(encoding="utf-8")
EN = (ROOT / "en.html").read_text(encoding="utf-8")
CSS = (ROOT / "home.css").read_text(encoding="utf-8")
FW = (ROOT / "firmware/index.html").read_text(encoding="utf-8")
FW_EN = (ROOT / "firmware/en.html").read_text(encoding="utf-8")
FW_CSS = (ROOT / "firmware/style.css").read_text(encoding="utf-8")
PROJECTS = "vario lap boat cnc rotary hud checker lipo hour".split()
MANIFESTS = "vario laptimer boat cnc rotary hud checker lipo hour".split()
fails = []


def check(name, ok, detail=""):
    print(("  ผ่าน    " if ok else "  ไม่ผ่าน  ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        fails.append(name)


def blocks(html):
    """ช่องตาราง ข้อ และย่อหน้า ตามลำดับในหน้า ตัดแท็กออก"""
    return [(t, re.sub(r"<[^>]+>", " ", x)) for t, x in re.findall(r"<(td|th|li|p)\b[^>]*>(.*?)</\1>", html, re.S)]


def tokens(tag, text):
    """ค่าที่แปลแล้วห้ามเปลี่ยน: ตัวเลขพร้อมหน่วย ชื่อขา (IO27, CN1) และชื่อสัญญาณตัวใหญ่ในตาราง"""
    found = re.findall(r"[A-Z]+[A-Za-z]*\d+\w*|\d+(?:\.\d+)?(?: ?(?:V|Ω|µF|A|W|k|Hz)(?![a-z]))?", text)
    return sorted(found + (re.findall(r"\b[A-Z]{2,}\b", text) if tag == "td" else []))


def unit():
    print("Unit")
    for page, base, html in (("หน้าแรก", ROOT, HOME + CSS), ("หน้าอังกฤษ", ROOT, EN + CSS), ("หน้าติดตั้ง", ROOT / "firmware", FW + FW_CSS), ("หน้าติดตั้งอังกฤษ", ROOT / "firmware", FW_EN + FW_CSS)):
        refs = set(re.findall(r'(?:src|href|manifest)="(?!https?:|mailto:|data:|#)([^"#]+)', html)) | {
            u for u in re.findall(r"url\([\"']?([^)\"']+)[\"']?\)", html) if not u.startswith("data:")}
        bad = [r for r in refs if not (base / r).resolve().exists()]
        check(f"{page}: ไฟล์ที่อ้างมีจริงครบ {len(refs)} รายการ", refs and not bad, bad)
        ids = re.findall(r'\sid="([^"]+)"', html)
        check(f"{page}: id ไม่ซ้ำ", len(ids) == len(set(ids)))
    check("หน้าแรกลิงก์ครบ 9 เฟิร์มแวร์ และปลายทางมี id จริง",
          re.findall(r'href="firmware/#(\w+)"', HOME) and
          set(re.findall(r'href="firmware/#(\w+)"', HOME)) == {*PROJECTS, "powerpack"} and
          all(f'id="{p}"' in FW for p in [*PROJECTS, "powerpack"]))
    imgs = re.findall(r"<img [^>]+>", HOME)
    check(f"รูป {len(imgs)} รูปมีคำอธิบายครบ", imgs and all(re.search(r'alt="[^"]{8,}"', i) for i in imgs))
    meta = [p.name for p in (ROOT / "img").iterdir() if re.search(rb"Exif\0\0|EXIF[\s\S]{4}|<x:xmpmeta", p.read_bytes())]
    check("รูปไม่มีข้อมูลแฝง (EXIF/GPS)", not meta, meta)
    check("ไม่มีอีเมลบนหน้าแรก", not re.search(r"@gmail", HOME, re.I))
    check("เครดิต by KungRC ใช้สีแบรนด์", "by <b>Kung<i>RC</i></b>" in HOME and "--brand: #ff8c00" in CSS)
    shape = lambda h: re.findall(r'(?:href|src)="([^"]+)"', h.split("</nav>")[1].replace("ax12/en.html", "ax12/").replace("firmware/en.html", "firmware/"))
    check("สองภาษามีผลงานและลิงก์ชุดเดียวกัน", shape(HOME) == shape(EN))
    check("หน้าอังกฤษไม่มีข้อความไทยตกค้าง", re.findall(r"[\u0e00-\u0e7f]+", EN) == ["ไทย"])
    a, b = blocks(FW), blocks(re.sub(r"<p data-en-only>.*?</p>", "", FW_EN))
    diff = [(x[1], y[1]) for x, y in zip(a, b) if tokens(*x) != tokens(*y)]
    check(f"คู่มือสองภาษา: ตัวเลข ขา และแรงดันตรงกันทั้ง {len(a)} ช่อง", len(a) == len(b) > 250 and not diff, (len(a), len(b), diff))
    attrs = lambda h: re.findall(r'(?:src|manifest|id|href)="([^"]+)"', h.split('<div class="panels">')[1])
    check("หน้าติดตั้งสองภาษามีปุ่ม ลิงก์ และ id ชุดเดียวกัน", attrs(FW) == attrs(FW_EN))
    left = re.sub(r'<(\w+)[^>]* lang="th"[^>]*>.*?</\1>', "", FW_EN)
    check("หน้าติดตั้งอังกฤษมีไทยเฉพาะชื่อปุ่มที่กำกับไว้", not re.findall(r"[\u0e00-\u0e7f]+", left), re.findall(r"[\u0e00-\u0e7f]+", left))
    for m in MANIFESTS:
        d = json.loads((ROOT / f"manifest_{m}.json").read_text(encoding="utf-8"))
        parts = [p["path"] for b in d["builds"] for p in b["parts"]]
        check(f"manifest_{m}: ไฟล์เฟิร์มแวร์อยู่ที่เดิม", all((ROOT / p).exists() for p in parts), parts)
    pack = ROOT / "powerpack"
    check("คู่มือ Power Pack เป็น PDF จริงทั้งสองภาษา", all((pack / f"CYD_PowerPack_r2_manual_{x}.pdf").read_bytes()[:5] == b"%PDF-" for x in ("TH", "EN")))
    with zipfile.ZipFile(pack / "CYD_PowerPack_r2_examples.zip") as z:
        names = {n.split("/", 1)[1] for n in z.namelist()}
        text = b"".join(z.read(n) for n in z.namelist())
    want = {"README.txt", "PowerPack_R2_Basic/PowerPack_R2_Basic.ino", "PowerPack_R2_Basic/kungrc_power.h",
            "PowerPack_R2_Screen/PowerPack_R2_Screen.ino", "PowerPack_R2_Screen/kungrc_power.h", "PowerPack_R2_Screen/User_Setup_CYD.h"}
    check("zip โค้ดตัวอย่างมีไฟล์ครบ และไม่มีพาธในเครื่อง", names == want and b"Users\\" not in text, names ^ want)
    check("CNAME ยังเป็น kungrc.dev", (ROOT / "CNAME").read_text().strip() == "kungrc.dev")


def status(url):
    for _ in range(8):   # เน็ตบางเส้นทางไป Cloudflare ถูกตัดแบบสุ่ม ลองซ้ำเฉพาะกรณีต่อไม่ติด ไม่ใช่กรณีเว็บตอบผิด
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Chrome/140"})   # สร้างใหม่ทุกรอบ ไม่งั้นตัวนับ redirect สะสมข้ามรอบ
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
    for f in re.findall(r'href="(powerpack/[^"]+)"', HOME):
        r = ctx.request.get(base + f)
        check(f"ดาวน์โหลดได้ตรงกับไฟล์ในเครื่อง: {f}", r.ok and r.body() == (ROOT / f).read_bytes(), r.status)
    shop = [re.findall(r's\.shopee\.co\.th/(\w+)', (ROOT / "firmware" / f).read_text(encoding="utf-8")) for f in ("index.html", "en.html")]
    check("ลิงก์ร้านแนะนำตรงกันทั้งสองภาษา และของ Power Pack ครบ", shop[0] == shop[1] and {"6q3WwaEshO", "5frZYT5JbO", "3g6VAjaPEE", "1W20aqBZOy"} <= set(shop[0]), shop)
    for home, want in (("", "firmware/#powerpack"), ("en.html", "firmware/en.html#powerpack")):
        page.goto(base + home)
        page.locator(f'a[href="{want}"]').click()
        page.wait_for_url("**/" + want)
        page.wait_for_function("(y => y >= -5 && y < innerHeight)(document.querySelector('#powerpack').getBoundingClientRect().y)", timeout=8000)   # หน้าเลื่อนแบบนุ่ม ต้องรอ
        check(f"หน้าแรก {home or 'ไทย'}: กดอุปกรณ์ที่ต้องใช้แล้วเห็นแถวแบต", True)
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
    page.goto(base + "firmware/en.html")
    page.locator("#boat .doclink").nth(1).click()
    check("ตัดเน็ตแล้วหน้าติดตั้งอังกฤษเปิดคู่มือได้ พร้อมหน้าตาครบ", page.locator("#boat dialog[open]").is_visible() and
          page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(16, 19, 24)")
    ctx.set_offline(False)
    page.close()
    unlock(base, ctx.browser)


def unlock(base, browser):
    """ขอรหัสในภาษาหนึ่ง ปลดล็อกในอีกภาษา: รหัสและสถานะต้องใช้ร่วมกัน"""
    for first, second in (("firmware/", "firmware/en.html"), ("firmware/en.html", "firmware/")):
        ctx = browser.new_context(service_workers="block")
        page = ctx.new_page()
        page.add_init_script("Crypto.prototype.getRandomValues = a => { a[0] = 123456; return a; }")
        page.goto(base + first)
        check(f"{first}: ปุ่มติดตั้ง Variometer ล็อกอยู่", page.locator("#varioLockBtn").is_visible() and not page.locator("#varioBtn").is_visible())
        page.locator("#varioLockBtn").click()
        page.locator("#varioReqBtn").click()
        page.wait_for_function("localStorage.getItem('kungrc_vario_req')")
        page.locator("#varioReqBox").wait_for()
        mail = page.input_value("#varioReqText")
        check(f"{first}: เลขคำขออยู่บรรทัดเดี่ยว และหน้าถอดรหัสจับได้ครบ", re.search(r"[A-Za-z0-9+/]{300,}={0,2}", mail)[0] == mail.strip().split("\n")[-1] and len(mail.strip().split("\n")[-1]) == 344)
        page.goto(base + second)
        page.locator("#varioLockBtn").click()
        page.fill("#varioCode", "654321")
        page.locator("#varioCodeForm .codego").click()
        page.wait_for_function("document.getElementById('varioCodeMsg').textContent")
        check(f"{second}: รหัสผิดไม่ปลดล็อก", not page.locator("#varioBtn").is_visible())
        page.fill("#varioCode", "123456")
        page.locator("#varioCodeForm .codego").click()
        page.locator("#varioBtn").wait_for()
        page.goto(base + first)
        check(f"ขอรหัสที่ {first} แล้วปลดล็อกได้ทั้งสองภาษา", page.locator("#varioBtn").is_visible())
        ctx.close()


def uat(base, browser, shots, screen):
    for name, w, h in (screen,):
        ctx = browser.new_context(viewport={"width": w, "height": h}, service_workers="block")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: r.status >= 400 and errors.append(r.url))
        page.goto(base, wait_until="networkidle")
        for y in range(0, page.evaluate("document.body.scrollHeight"), h):   # ให้รูป lazy โหลดครบ
            page.evaluate(f"scrollTo({{top:{y},behavior:'instant'}})")
            page.wait_for_timeout(120)
        try:   # networkidle ครบไปตั้งแต่ก่อนเลื่อน จึงต้องรอที่ตัวรูปเอง
            page.wait_for_function("[...document.images].every(i => i.naturalWidth)", timeout=15000)
        except Exception:
            pass   # รูปที่ไม่ขึ้นจะถูกรายงานในข้อถัดไป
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
        page.get_by_role("link", name="Install CYD firmware").click()
        page.wait_for_url("**/firmware/en.html")
        check(f"{name}: จากหน้าอังกฤษไปหน้าติดตั้งอังกฤษ", "Install ESP32" in page.inner_text("h1"))
        page.wait_for_load_state("networkidle")
        check(f"{name}: วันที่อัปเดตเป็นปี ค.ศ.", re.search(r"Last updated .*20\d\d", page.inner_text("#lapDate")), page.inner_text("#lapDate"))
        if shots:
            page.screenshot(path=f"{shots}/fwen_{w}.png")
        for url in ("firmware/en.html", "firmware/"):
            page.goto(base + url)
            wide = page.evaluate("""() => [...document.querySelectorAll('.doclink')].filter(b => {
                b.click(); const d = b.nextElementSibling, bad = !d.open || d.scrollWidth > d.clientWidth + 1; d.close(); return bad;
            }).map(b => b.textContent)""")
            over = page.evaluate("document.documentElement.scrollWidth - innerWidth")
            check(f"{name}: {url} ไม่ล้นจอ และคู่มือทุกหน้าต่างอ่านได้ครบ", over <= 0 and not wide, (over, wide))
        page.get_by_role("link", name="English").click()
        page.wait_for_url("**/firmware/en.html")
        if shots:
            for n, pid in ((1, "boat"), (2, "lipo"), (2, "hour")):
                page.locator(f"#{pid} .doclink").nth(n).click()
                page.screenshot(path=f"{shots}/dlg_{pid}_{w}.png")
                page.locator(f"#{pid} dialog[open] .docx").click()
        page.get_by_role("link", name="KungRC home").click()
        page.wait_for_url("**/en.html")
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

    def run(job):   # แต่ละงานเปิดเบราว์เซอร์ของตัวเอง จึงรันพร้อมกันได้
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome")
            job(b)
            b.close()
    screens = (("มือถือ", 375, 812), ("แท็บเล็ต", 820, 1180), ("คอม", 1440, 900))
    jobs = [lambda b: sit(base, b.new_context())] + [lambda b, s=s: uat(base, b, shots, s) for s in screens]
    print("SIT + UAT")
    with ThreadPoolExecutor(len(jobs)) as ex:
        list(ex.map(run, jobs))
    print(f"\nไม่ผ่าน {len(fails)} ข้อ" if fails else "\nผ่านทั้งหมด")
    sys.exit(bool(fails))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
