from app import app


def test_giris_sayfasi_aciliyor():
    client = app.test_client()
    yanit = client.get("/giris")
    assert yanit.status_code == 200


def test_kayit_sayfasi_aciliyor():
    client = app.test_client()
    yanit = client.get("/kayit")
    assert yanit.status_code == 200


def test_oyun_detay_sayfasi_aciliyor(monkeypatch):
    sahte_oyun = {
        "id": 1942,
        "ad": "The Witcher 3: Wild Hunt",
        "ozet": "Canavar avcısı Geralt'ın macerası.",
        "hikaye": "",
        "yil": 2015,
        "cikis_tarihi": "19 Mayıs 2015",
        "kapak_url": None,
        "arkaplan_url": None,
        "turler": ["Role-playing (RPG)"],
        "platformlar": [
            {
                "ad": "PC",
                "kisaltma": "PC",
                "logo_url": None,
            },
            {
                "ad": "PlayStation 4",
                "kisaltma": "PS4",
                "logo_url": "https://images.igdb.com/igdb/image/upload/t_logo_med/pl6f.png",
            },
        ],
        "gelistiriciler": ["CD Projekt RED"],
        "yayincilar": ["CD Projekt"],
        "ekran_goruntuleri": [],
        "yildiz_puan": 4.6,
        "yuzdelik_puan": 92,
        "oy_sayisi": 3000,
        "kullanici_yildiz_puan": 4.7,
        "kullanici_yuzdelik_puan": 94,
        "kullanici_oy_sayisi": 2500,
        "elestirmen_puan": 93,
        "elestirmen_oy_sayisi": 100,
    }
    monkeypatch.setattr("app.oyun_detay_getir", lambda oyun_id: sahte_oyun)

    client = app.test_client()
    yanit = client.get("/oyun/1942")
    govde = yanit.get_data(as_text=True)

    assert yanit.status_code == 200
    assert "The Witcher 3: Wild Hunt" in govde
    assert "CD Projekt RED" in govde
    assert "19 Mayıs 2015" in govde
    assert "https://images.igdb.com/igdb/image/upload/t_logo_med/pl6f.png" in govde
    assert 'alt="PlayStation 4"' in govde
    assert ">PC<" in govde or "PC" in govde


def test_olmayan_oyun_404_doner(monkeypatch):
    monkeypatch.setattr("app.oyun_detay_getir", lambda oyun_id: None)

    client = app.test_client()
    yanit = client.get("/oyun/999999999")
    assert yanit.status_code == 404
