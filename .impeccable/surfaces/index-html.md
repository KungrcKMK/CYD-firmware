---
version: 1
slug: "index-html"
primary_target: "firmware/index.html"
related_targets: []
---

## Scope

หน้าเดียว `firmware/index.html` (kungrc.dev/firmware/) — โหมด Persuade: ผู้มาใหม่ต้องแฟลชสำเร็จเร็วสุด · คงฟังก์ชันเดิมครบ: esp-web-install-button ×8, เวอร์ชัน/วันที่จาก manifest, คู่มือแบบ dialog ×23, ตารางต่อสาย, ร้านค้า Shopee, ผังพิน, เคส 3D · ไม่มีตัวนับ interest (ถอดถาวร) · footer ไม่มีประโยค "ไม่ต้องกลับมาหน้านี้อีก" และไม่มีลิงก์ GitHub ซ้ำ (ผู้ใช้สั่งตัด 2026-11-05)

## Direction contract

THESIS: หน้า installer แบบมาตรฐานหมวด เล่นตรง ๆ เต็มฝีมือ (standing exit — ผู้ใช้ขอ "ทางการกว่านี้" 2026-11-05) — เทียบชั้นหน้า Download ของเว็บบริษัทซอฟต์แวร์ (VS Code / Chrome) · ปฏิเสธลูกเล่นเชิงโลกทุกชนิด: ไม่มี event display, ไม่มีผังวงจร, ไม่มี stencil/นีออน — ความน่าเชื่อถือมาจากความเรียบ สะอาด และระเบียบ

OWN-WORLD: พื้นมืดนิวทรัล #101318, การ์ด #161b22, เส้น hairline #262c36, well #0d1117, ตัวอักษร #e6e9ee/#98a1ad · สีประจำ 8 โปรเจกต์ (brand commitment) ใช้เป็นจุดระบุตัวตนบนการ์ดและปุ่มติดตั้งแบบ solid fill ตัวอักษรเข้ม · ฟอนต์ระบบ Segoe UI/Noto Sans Thai ทั้งหน้า — Orbitron เหลือบทเดียวคือโลโก้ KUNGRC บน navbar · มุมมน 6-10px เงานุ่มจาง · ลิงก์สีฟ้า #05c7f2 · ไอคอนทุกตัวเป็น SVG เส้นสะอาด

STORY: เปิดมาเหมือนหน้าดาวน์โหลดของบริษัทซอฟต์แวร์: navbar โลโก้+เมนู → หัวเรื่องบอกงานในบรรทัดเดียว → ขั้นตอน 1-2-3 แบบสุขุม → การ์ดเฟิร์มแวร์ 8 ใบพร้อมปุ่มติดตั้ง เวอร์ชัน/วันที่สด → ลึกลงไปผังพิน/อุปกรณ์/เคสจัดเป็นหมวดสะอาด

FIRST VIEWPORT (1440×900): navbar บาง (KUNGRC ซ้าย · ลิงก์ ผังพิน/อุปกรณ์/เคส · ปุ่ม GitHub ขวา) · hero ชิดซ้าย: h1 "ติดตั้งเฟิร์มแวร์ ESP32 CYD ผ่านเบราว์เซอร์" + คำรองหนึ่งบรรทัด + แถวขั้นตอน 1-2-3 ตัวเลขในวงกลมหม่น + บรรทัดช่วยเหลือไดรเวอร์ · ใต้ลงมาการ์ด 8 ใบแถวเดียว (subgrid เดิม): ไอคอนเหนือชื่อสีประจำตัว, คำโปรย, ปุ่มติดตั้ง solid สีประจำตัว, เวอร์ชัน/วันที่ mono — ปุ่มทั้ง 8 เหนือ fold

FORM: canon / มาตรฐานหมวด (standing exit — ไม่ผ่านการจับฉลาก เป็นสิทธิ์เลือกตรงของผู้ใช้) · craft bar = หน้า Download ของ VS Code / Chrome · seed: none (canon)

SIGNATURE INTERACTION + MOTION: น้อยและสุภาพ — hover การ์ดยกเงาเล็กน้อย + ปุ่มสว่างขึ้น, dialog คู่มือเปิดกลางจอแบบ modal สะอาด · ไม่มีแอนิเมชันตกแต่งอื่น · prefers-reduced-motion ไม่ต้องมีอะไรต้องปิดเพราะไม่มี motion ตกแต่งอยู่แล้ว

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
