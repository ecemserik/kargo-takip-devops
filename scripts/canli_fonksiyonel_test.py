"""Canlı sisteme karşı uçtan uca fonksiyonel test (TASK-24).

Birim/entegrasyon testlerinden farkı: uygulamayı içeriden değil, dışarıdan, gerçek
bir kullanıcı gibi HTTPS üzerinden dener. Render'daki canlı sürümde dört temel
fonksiyonun (F1-F4) ve hata senaryolarının çalıştığını doğrular.

Yalnızca Python standart kütüphanesini kullanır; ek kurulum gerekmez.

Kullanım:
    python3 scripts/canli_fonksiyonel_test.py
    python3 scripts/canli_fonksiyonel_test.py --url http://127.0.0.1:8000
    python3 scripts/canli_fonksiyonel_test.py --rapor test-raporu.md

Her istekte X-Request-ID başlığı "fonk-<adım>" olarak gönderilir; böylece aynı
istekler Render loglarında aranarak bulunabilir. Bir senaryo başarısız olursa
çıkış kodu 1 olur (CI'da adımı kırmızıya çevirir).
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime

VARSAYILAN_URL = "https://kargo-takip-devops.onrender.com"
TAKIP_NO_DESENI = re.compile(r"^KG\d{9}TR$")
S10_AGIRLIKLAR = (8, 6, 4, 2, 3, 5, 9, 7)


def s10_kontrol_hanesi(seri: str) -> int:
    toplam = sum(int(r) * a for r, a in zip(seri, S10_AGIRLIKLAR, strict=True))
    kalan = 11 - (toplam % 11)
    return {10: 0, 11: 5}.get(kalan, kalan)


def istek(base_url, yontem, yol, govde=None, request_id="fonk"):
    veri = json.dumps(govde).encode() if govde is not None else None
    req = urllib.request.Request(
        base_url + yol,
        data=veri,
        method=yontem,
        headers={"Content-Type": "application/json", "X-Request-ID": request_id},
    )
    baslangic = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=90) as cevap:
            kod, ham = cevap.status, cevap.read()
    except urllib.error.HTTPError as hata:
        kod, ham = hata.code, hata.read()
    sure_ms = (time.perf_counter() - baslangic) * 1000
    try:
        icerik = json.loads(ham) if ham else None
    except json.JSONDecodeError:
        icerik = ham.decode(errors="replace")
    return kod, icerik, sure_ms


def durum_olmali(beklenen):
    def dogrula(c):
        assert c["current_status"] == beklenen, f"durum {c['current_status']}, beklenen {beklenen}"

    return dogrula


def en_az(adet):
    def dogrula(c):
        assert len(c) >= adet, f"en az {adet} kayıt bekleniyordu, {len(c)} geldi"

    return dogrula


class Senaryo:
    def __init__(self, base_url):
        self.base_url = base_url
        self.sonuclar = []
        self.adim = 0

    def kontrol(self, ad, yontem, yol, beklenen_kod, govde=None, dogrula=None):
        self.adim += 1
        rid = f"fonk-{self.adim:02d}"
        kod, icerik, sure = istek(self.base_url, yontem, yol, govde, rid)
        hata = None
        if kod != beklenen_kod:
            hata = f"beklenen {beklenen_kod}, gelen {kod}: {str(icerik)[:120]}"
        elif dogrula:
            try:
                dogrula(icerik)
            except AssertionError as e:
                hata = str(e) or "içerik doğrulaması başarısız"
        self.sonuclar.append(
            {
                "no": self.adim,
                "ad": ad,
                "istek": f"{yontem} {yol}",
                "kod": kod,
                "sure_ms": sure,
                "basarili": hata is None,
                "hata": hata,
            }
        )
        isaret = "GEÇTİ" if hata is None else "KALDI"
        print(f"[{isaret}] {self.adim:02d} {ad:<52} {kod}  {sure:7.0f} ms")
        if hata:
            print(f"        -> {hata}")
        return icerik


def calistir(base_url):
    s = Senaryo(base_url)
    print(f"Hedef: {base_url}\n")

    def ok(c):
        assert c["durum"] == "ok", f"durum={c.get('durum')}"

    saglik = s.kontrol("Sağlık kontrolü", "GET", "/health", 200, dogrula=ok)

    # F1 - Gönderi oluşturma
    yeni = {
        "sender_name": "Fonksiyonel Test",
        "receiver_name": "Canlı Ortam",
        "origin_city": "İstanbul",
        "destination_city": "Sivas",
    }

    def f1(c):
        assert TAKIP_NO_DESENI.match(c["tracking_no"]), "takip no S10 biçiminde değil"
        seri, hane = c["tracking_no"][2:10], int(c["tracking_no"][10])
        assert s10_kontrol_hanesi(seri) == hane, "kontrol hanesi hatalı"
        assert c["current_status"] == "KABUL_EDILDI"
        assert len(c["events"]) == 1

    gonderi = s.kontrol("F1 Gönderi oluştur (S10 takip no)", "POST", "/shipments", 201, yeni, f1)
    if not gonderi or "tracking_no" not in gonderi:
        return s.sonuclar, saglik
    no = gonderi["tracking_no"]
    yol = f"/shipments/{no}"

    # F2 - Sorgulama
    def f2(c):
        assert c["tracking_no"] == no and c["destination_city"] == "Sivas"

    s.kontrol("F2 Takip no ile sorgula", "GET", yol, 200, dogrula=f2)
    s.kontrol("F2 Küçük harf / boşluklu numara kabul edilir", "GET", f"/shipments/%20{no.lower()}%20", 200, dogrula=f2)

    # F3 - Durum güncelleme (geçerli yol)
    adimlar = [
        ("TRANSFER_MERKEZINDE", "İstanbul Anadolu Transfer Merkezi"),
        ("TRANSFER_MERKEZINDE", "Sivas Transfer Merkezi"),
        ("DAGITIMA_CIKTI", "Sivas Merkez Şube"),
    ]
    for durum, konum in adimlar:
        s.kontrol(
            f"F3 Durum -> {durum}",
            "PATCH",
            f"{yol}/status",
            200,
            {"status": durum, "location": konum},
            durum_olmali(durum),
        )

    # F3 - Geçersiz geçiş 409
    def f3_409(c):
        assert "izin_verilen_durumlar" in c["detail"], "izin verilen durumlar dönmedi"

    s.kontrol("F3 Geçersiz geçiş (DAGITIMA_CIKTI -> KABUL_EDILDI) 409", "PATCH", f"{yol}/status", 409, {"status": "KABUL_EDILDI", "location": "Sivas"}, f3_409)

    s.kontrol("F3 Durum -> TESLIM_EDILDI", "PATCH", f"{yol}/status", 200, {"status": "TESLIM_EDILDI", "location": "Sivas Divriği", "note": "Alıcıya teslim edildi"})
    s.kontrol("F3 Son durumdan sonra değişiklik reddedilir 409", "PATCH", f"{yol}/status", 409, {"status": "IADE_EDILDI", "location": "Sivas"})

    def gecmis(c):
        assert c["current_status"] == "TESLIM_EDILDI"
        assert len(c["events"]) == 5, f"5 hareket bekleniyordu, {len(c['events'])} geldi"

    s.kontrol("F2 Hareket geçmişi (5 kayıt, sıralı)", "GET", yol, 200, dogrula=gecmis)

    # F4 - Listeleme / filtre
    def f4(c):
        assert any(g["tracking_no"] == no for g in c), "yeni gönderi listede yok"
        assert all(g["current_status"] == "TESLIM_EDILDI" for g in c), "filtre dışı kayıt var"

    s.kontrol("F4 Duruma göre filtrele (TESLIM_EDILDI)", "GET", "/shipments?status=TESLIM_EDILDI", 200, dogrula=f4)
    s.kontrol("F4 Tüm gönderileri listele", "GET", "/shipments", 200, dogrula=en_az(4))

    # Hata senaryoları
    s.kontrol("Hata: kontrol hanesi yanlış numara 422", "GET", "/shipments/KG100000176TR", 422)
    seri = "99999999"
    var_olmayan = f"KG{seri}{s10_kontrol_hanesi(seri)}TR"
    s.kontrol("Hata: geçerli ama kayıtlı olmayan numara 404", "GET", f"/shipments/{var_olmayan}", 404)
    s.kontrol("Hata: eksik alanla gönderi oluşturma 422", "POST", "/shipments", 422, {"sender_name": "A"})
    s.kontrol("Hata: geçersiz durum filtresi 422", "GET", "/shipments?status=KAYIP", 422)

    return s.sonuclar, saglik


def rapor_yaz(dosya, base_url, sonuclar, saglik):
    gecen = sum(r["basarili"] for r in sonuclar)
    satirlar = [
        "# Canlı Fonksiyonel Test Raporu",
        "",
        f"- Hedef: {base_url}",
        f"- Zaman (UTC): {datetime.now(UTC).isoformat(timespec='seconds')}",
    ]
    if isinstance(saglik, dict):
        satirlar.append(f"- Sürüm: {saglik.get('surum')} (commit `{saglik.get('commit')}`, ortam {saglik.get('ortam')})")
    satirlar += [
        f"- Sonuç: **{gecen}/{len(sonuclar)} senaryo geçti**",
        "",
        "| # | Senaryo | İstek | HTTP | Süre (ms) | Sonuç |",
        "|---|---|---|---|---|---|",
    ]
    for r in sonuclar:
        sonuc = "✅" if r["basarili"] else f"❌ {r['hata']}"
        satirlar.append(f"| {r['no']} | {r['ad']} | `{r['istek']}` | {r['kod']} | {r['sure_ms']:.0f} | {sonuc} |")
    with open(dosya, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=VARSAYILAN_URL)
    parser.add_argument("--rapor", help="Markdown raporun yazılacağı dosya")
    args = parser.parse_args()
    base_url = args.url.rstrip("/")

    sonuclar, saglik = calistir(base_url)
    gecen = sum(r["basarili"] for r in sonuclar)
    print(f"\nSonuç: {gecen}/{len(sonuclar)} senaryo geçti")
    if args.rapor:
        rapor_yaz(args.rapor, base_url, sonuclar, saglik)
        print(f"Rapor: {args.rapor}")
    return 0 if gecen == len(sonuclar) and sonuclar else 1


if __name__ == "__main__":
    sys.exit(main())
