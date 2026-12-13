"""API uç noktaları testleri (FastAPI TestClient ile)."""

NEW_SHIPMENT = {
    "sender_name": "Ece Şerik",
    "receiver_name": "Ali Veli",
    "origin_city": "İstanbul",
    "destination_city": "İzmir",
}
DELIVERED = "KG100000175TR"  # örnek veri: teslim edilmiş, 5 hareket
IN_TRANSFER = "KG200004524TR"  # örnek veri: transfer merkezinde


# ---------- F1: Gönderi oluşturma ----------


def test_gonderi_olusturma(client):
    r = client.post("/shipments", json=NEW_SHIPMENT)
    assert r.status_code == 201
    body = r.json()
    assert body["tracking_no"].startswith("KG") and body["tracking_no"].endswith("TR")
    assert body["current_status"] == "KABUL_EDILDI"
    assert len(body["events"]) == 1
    assert body["events"][0]["location"] == "İstanbul Şube"


def test_eksik_bilgiyle_gonderi_olusturulamaz(client):
    r = client.post("/shipments", json={**NEW_SHIPMENT, "sender_name": "A"})
    assert r.status_code == 422


# ---------- F2: Sorgulama ----------


def test_takip_numarasiyla_sorgulama(client):
    r = client.get(f"/shipments/{DELIVERED}")
    assert r.status_code == 200
    assert r.json()["current_status_label"] == "Teslim edildi"
    assert len(r.json()["events"]) == 5


def test_kucuk_harfle_sorgulama(client):
    assert client.get(f"/shipments/{DELIVERED.lower()}").status_code == 200


def test_kontrol_hanesi_hatali_numara_422(client):
    assert client.get("/shipments/KG100000176TR").status_code == 422


def test_olmayan_numara_404(client):
    assert client.get("/shipments/KG473124829TR").status_code == 404


# ---------- F3: Durum güncelleme ----------


def test_gecerli_durum_gecisi(client):
    r = client.patch(
        f"/shipments/{IN_TRANSFER}/status",
        json={"status": "DAGITIMA_CIKTI", "location": "Bursa Nilüfer Şube"},
    )
    assert r.status_code == 200
    assert r.json()["current_status"] == "DAGITIMA_CIKTI"
    assert r.json()["events"][-1]["location"] == "Bursa Nilüfer Şube"


def test_gecersiz_durum_gecisi_409(client):
    r = client.patch(
        f"/shipments/{IN_TRANSFER}/status",
        json={"status": "TESLIM_EDILDI", "location": "Bursa"},
    )
    assert r.status_code == 409
    assert "Dağıtıma çıktı" in r.json()["detail"]["izin_verilen_durumlar"]


def test_teslim_edilmis_gonderi_degistirilemez(client):
    r = client.patch(
        f"/shipments/{DELIVERED}/status",
        json={"status": "DAGITIMA_CIKTI", "location": "Ankara"},
    )
    assert r.status_code == 409


def test_bilinmeyen_durum_kodu_422(client):
    r = client.patch(
        f"/shipments/{IN_TRANSFER}/status",
        json={"status": "UCTU", "location": "Bursa"},
    )
    assert r.status_code == 422


# ---------- F4: Listeleme ----------


def test_tum_gonderileri_listeleme(client):
    r = client.get("/shipments")
    assert r.status_code == 200
    assert len(r.json()) == 3  # örnek veri


def test_duruma_gore_filtreleme(client):
    r = client.get("/shipments", params={"status": "TESLIM_EDILDI"})
    assert [s["tracking_no"] for s in r.json()] == [DELIVERED]


def test_gecersiz_filtre_422(client):
    assert client.get("/shipments", params={"status": "UCTU"}).status_code == 422


# ---------- Uçtan uca senaryo ----------


def test_uctan_uca_gonderi_akisi(client):
    tracking_no = client.post("/shipments", json=NEW_SHIPMENT).json()["tracking_no"]

    steps = [
        ("TRANSFER_MERKEZINDE", "İstanbul Transfer Merkezi"),
        ("DAGITIMA_CIKTI", "İzmir Bornova Şube"),
        ("TESLIM_EDILEMEDI", "İzmir Bornova"),
        ("DAGITIMA_CIKTI", "İzmir Bornova Şube"),
        ("TESLIM_EDILDI", "İzmir Bornova"),
    ]
    for status, location in steps:
        r = client.patch(
            f"/shipments/{tracking_no}/status",
            json={"status": status, "location": location},
        )
        assert r.status_code == 200

    detail = client.get(f"/shipments/{tracking_no}").json()
    assert detail["current_status"] == "TESLIM_EDILDI"
    assert len(detail["events"]) == 6

    delivered = client.get("/shipments", params={"status": "TESLIM_EDILDI"}).json()
    assert tracking_no in [s["tracking_no"] for s in delivered]
