// ใช้ร่วมกันทั้ง index.html (ไทย) และ en.html (อังกฤษ)
var EN = document.documentElement.lang === 'en';
function t(th, en) { return EN ? en : th; }

// ---- เวอร์ชัน + วันที่อัปเดตล่าสุด: อ่านสดจาก manifest*.json ----
// (ไม่ต้องมาแก้เลขในหน้านี้เองทุกรุ่น — อัปเดต manifest ที่ไหนก็ขึ้นตรงนี้เอง)
function loadReleaseMeta(prefix, manifestFile) {
  fetch('../' + manifestFile + '?_=' + Date.now())
    .then(function (r) { return r.json(); })
    .then(function (m) {
      var el = document.getElementById(prefix + 'Ver');
      if (el) el.textContent = 'v' + m.version;
      var de = document.getElementById(prefix + 'Date');
      if (de && m.updated) {
        var d = new Date(m.updated + 'T00:00:00');
        de.textContent = t('อัปเดตล่าสุด ', 'Last updated ') + d.toLocaleDateString(t('th-TH', 'en-GB'), { day: 'numeric', month: 'short', year: 'numeric' });
      }
    })
    .catch(function () {});
}
loadReleaseMeta('vario', 'manifest_vario.json');
loadReleaseMeta('lap', 'manifest_laptimer.json');
loadReleaseMeta('boat', 'manifest_boat.json');
loadReleaseMeta('cnc', 'manifest_cnc.json');
loadReleaseMeta('rotary', 'manifest_rotary.json');
loadReleaseMeta('hud', 'manifest_hud.json');
loadReleaseMeta('chk', 'manifest_checker.json');
loadReleaseMeta('lipo', 'manifest_lipo.json');
loadReleaseMeta('hour', 'manifest_hour.json');

// ---- ปุ่มติดตั้ง Variometer ต้องขอรหัสทีละคำขอ (ผู้ใช้สั่ง 2026-12-14) ----
// กดขอ: สุ่มรหัส 6 หลักในเบราว์เซอร์ → เข้ารหัสด้วยกุญแจสาธารณะ RSA ของ KungRC ใส่อีเมล → เจ้าของถอดด้วย owner-vario.html แล้วโทรบอก
// หน้าเว็บเก็บแค่แฮชของรหัส ผู้ขอจึงเห็นรหัสจากอีเมลของตัวเองไม่ได้ และรหัสใช้ได้กับเบราว์เซอร์ที่ขอเท่านั้น
// shortcut: ล็อกฝั่งเบราว์เซอร์เท่านั้น ไฟล์ .bin ใน repo สาธารณะยังดาวน์โหลดตรงได้ — กันจริงต้องย้ายไฟล์ไปที่ที่มีเซิร์ฟเวอร์ตรวจสิทธิ์
var VARIO_PUB = 'MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA2iqdiz/KutBX+T2OwnpP4uNpAFOCisuaUAIuBAFsFnO21PJJZgTVm/Ps03VMDHvyf4XUwNf4c6FDub8nQI/GqoST2j5EHYUZIysj5o5qZLGQiFBrXKyTpHApMXi2f899QfWMlW33T4jmLeR5B9/9Q+F2ajKUUaqMwPe/RtjUfdyjOzjH1F38av6jfC7ENVyOPg9VKNVTg4bLm4BSezSI1x6iEjtG8v0vK+/lHy3PHcMm07CaGLLZRTn7vfwzRYlyWMniQLP7SOJWhW2wlrJErh65h49w1LE/hKMndejx26SRQP1+9D8pGDt/7CLG09E8RpTLvA4culQjj7McIOIFmQIDAQAB';
var VARIO_MAIL = 'pitak.ttg@gmail.com';
function b64(buf) { return btoa(String.fromCharCode.apply(null, new Uint8Array(buf))); }
function sha256hex(text) {
  return crypto.subtle.digest('SHA-256', new TextEncoder().encode('kungrc-vario-v2:' + text)).then(function (buf) {
    return Array.prototype.map.call(new Uint8Array(buf), function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
  });
}
function varioUnlocked() {
  document.getElementById('varioLockBtn').hidden = true;
  document.getElementById('varioBtn').hidden = false;
}
try { if (localStorage.getItem('kungrc_vario_unlock2') === '1') varioUnlocked(); } catch (e) {}
(function () {
  var dlg = document.getElementById('varioLockDlg');
  var input = document.getElementById('varioCode'), msg = document.getElementById('varioCodeMsg');
  var box = document.getElementById('varioReqBox'), text = document.getElementById('varioReqText');
  function pending() { try { return JSON.parse(localStorage.getItem('kungrc_vario_req') || 'null'); } catch (e) { return null; } }
  function body(ct) {
    // เลขคำขอต้องอยู่บรรทัดของตัวเอง: หน้าถอดรหัสจับตัวอักษรอังกฤษที่ติดกันเป็นส่วนหนึ่งของเลข
    return t('ขอรหัสติดตั้ง Variometer\n\nชื่อ: \nเบอร์โทรกลับ: \n\nเลขคำขอ (ห้ามแก้):\n',
             'Variometer install code request\n\nName: \nPhone number (with country code): \n\nRequest number (do not edit):\n') + ct + '\n';
  }
  function showReq(ct) {
    text.value = body(ct); box.hidden = false;
    location.href = 'mailto:' + VARIO_MAIL + '?subject=' + encodeURIComponent(t('ขอรหัสติดตั้ง Variometer', 'Variometer install code request')) +
                    '&body=' + encodeURIComponent(body(ct));
  }
  document.getElementById('varioLockBtn').addEventListener('click', function () {
    msg.textContent = '';
    var p = pending();
    if (p) { text.value = body(p.ct); box.hidden = false; }
    dlg.showModal();
  });
  document.getElementById('varioReqBtn').addEventListener('click', function () {
    var p = pending();
    if (p) { showReq(p.ct); return; }                 // ขอไปแล้ว: ส่งคำขอเดิมซ้ำ รหัสที่โทรบอกจะยังตรง
    var n = new Uint32Array(1); crypto.getRandomValues(n);
    var code = String(n[0] % 1000000).padStart(6, '0');
    var der = Uint8Array.from(atob(VARIO_PUB), function (c) { return c.charCodeAt(0); });
    crypto.subtle.importKey('spki', der, { name: 'RSA-OAEP', hash: 'SHA-256' }, false, ['encrypt'])
      .then(function (key) { return crypto.subtle.encrypt({ name: 'RSA-OAEP' }, key, new TextEncoder().encode(code)); })
      .then(function (ct) {
        var c64 = b64(ct);
        return sha256hex(code).then(function (h) {
          localStorage.setItem('kungrc_vario_req', JSON.stringify({ h: h, ct: c64 }));
          showReq(c64);
        });
      })
      .catch(function () { msg.textContent = t('เบราว์เซอร์นี้สร้างคำขอไม่ได้ ลองใช้ Chrome หรือ Edge รุ่นใหม่', 'This browser cannot create a request. Try a recent Chrome or Edge'); });
  });
  document.getElementById('varioReqCopy').addEventListener('click', function () {
    navigator.clipboard.writeText(text.value).then(function () { msg.textContent = t('คัดลอกแล้ว', 'Copied'); });
  });
  document.getElementById('varioCodeForm').addEventListener('submit', function (e) {
    e.preventDefault();
    var code = input.value.replace(/\D/g, ''), p = pending();
    if (!p) { msg.textContent = t('กดขอรหัสทางอีเมลก่อน', 'Request a code by email first'); return; }
    if (code.length !== 6) { msg.textContent = t('รหัสต้องเป็นตัวเลข 6 หลัก', 'The code must be 6 digits'); return; }
    sha256hex(code).then(function (h) {
      if (h !== p.h) { msg.textContent = t('รหัสไม่ตรงกับคำขอของเครื่องนี้ ตรวจตัวเลขอีกครั้ง', 'This code does not match the request from this device. Check the digits'); return; }
      try { localStorage.setItem('kungrc_vario_unlock2', '1'); localStorage.removeItem('kungrc_vario_req'); } catch (e) {}
      dlg.close();
      varioUnlocked();
      document.querySelector('#varioBtn .inst').focus();
    });
  });
})();

// ---- PWA: ติดตั้งเป็นแอปได้ + เปิดหน้า/คู่มือ/ผังพินได้ตอนไม่มีเน็ต (เฟิร์มแวร์ยังต้องใช้เน็ต) ----
if ('serviceWorker' in navigator) navigator.serviceWorker.register("../sw.js");

// ---- คู่มือแบบหน้าต่าง ----
document.querySelectorAll('.doclink').forEach(function (btn) {
  btn.addEventListener('click', function () { btn.nextElementSibling.showModal(); });
});
document.querySelectorAll('.docdlg').forEach(function (dlg) {
  dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  dlg.querySelector('.docx').addEventListener('click', function () { dlg.close(); });
});

