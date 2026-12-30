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
    assert "fa-steam" in govde
    assert "fa-playstation" in govde


def test_olmayan_oyun_404_doner(monkeypatch):
    monkeypatch.setattr("app.oyun_detay_getir", lambda oyun_id: None)

    client = app.test_client()
    yanit = client.get("/oyun/999999999")
    assert yanit.status_code == 404


def test_ilk_acilis_giris_sayfasina_yonlendirir():
    client = app.test_client()
    yanit = client.get("/", follow_redirects=False)
    assert yanit.status_code == 302
    assert "/giris" in yanit.headers["Location"]


def test_giris_yapmis_kullanici_direkt_ana_sayfaya_gelir(monkeypatch):
    monkeypatch.setattr("app.get_home_categories", lambda limit_per_category=10: [])

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["kullanici_id"] = 1
        sess["kullanici_adi"] = "haktan"

    yanit = client.get("/", follow_redirects=False)
    assert yanit.status_code == 200
    assert "@haktan" in yanit.get_data(as_text=True)

    giris_yaniti = client.get("/giris", follow_redirects=False)
    assert giris_yaniti.status_code == 302
    assert giris_yaniti.headers["Location"].endswith("/")


def test_cikis_oturumu_temizler_ve_girise_yonlendirir():
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["kullanici_id"] = 1
        sess["kullanici_adi"] = "haktan"

    yanit_cikis = client.get("/cikis", follow_redirects=False)
    assert yanit_cikis.status_code == 302
    assert "/giris" in yanit_cikis.headers["Location"]

    tekrar_ana = client.get("/", follow_redirects=False)
    assert tekrar_ana.status_code == 302
    assert "/giris" in tekrar_ana.headers["Location"]


def test_profil_giris_gerektirir():
    client = app.test_client()
    yanit = client.get("/profil", follow_redirects=False)
    assert yanit.status_code == 302
    assert "/giris" in yanit.headers["Location"]


def test_profil_guncelleme_ve_oyun_listesi(monkeypatch, tmp_path):
    from db import kullanici_bul, tablo_olustur
    from logic import kayit_isle

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_profil.db"))
    tablo_olustur()
    kayit_isle("Haktan Dinçel", "haktan", "haktan@ornek.com", "sifre1234", "sifre1234")
    kullanici = kullanici_bul("haktan")

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["kullanici_id"] = kullanici["id"]
        sess["kullanici_adi"] = kullanici["kullanici_adi"]
        sess["ad"] = kullanici["ad"]

    client.post(
        "/profil/guncelle",
        data={
            "ad": "Mehmet Haktan",
            "biyografi": "RPG sever.",
        },
    )
    client.post(
        "/oyun/1942/liste",
        data={
            "durum": "bitirildi",
            "oyun_adi": "The Witcher 3",
            "yil": "2015",
        },
    )

    profil_yanit = client.get("/profil")
    govde = profil_yanit.get_data(as_text=True)
    assert profil_yanit.status_code == 200
    assert "Mehmet Haktan" in govde
    assert "RPG sever." in govde
    assert "The Witcher 3" in govde

    acik_profil = client.get("/kullanici/haktan")
    assert acik_profil.status_code == 200
    assert "The Witcher 3" in acik_profil.get_data(as_text=True)


def test_olmayan_kullanici_profili_404_doner(monkeypatch, tmp_path):
    from db import tablo_olustur

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_404.db"))
    tablo_olustur()

    client = app.test_client()
    yanit = client.get("/kullanici/olmayan_uye")
    assert yanit.status_code == 404


def test_uyeler_sayfasi_listeler(monkeypatch, tmp_path):
    from db import kullanici_bul, tablo_olustur
    from logic import kayit_isle

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_uyeler.db"))
    tablo_olustur()
    kayit_isle(
        "Mehmet Karaman", "Hawkaye", "hawkaye@ornek.com", "sifre1234", "sifre1234"
    )
    kullanici = kullanici_bul("Hawkaye")

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["kullanici_id"] = kullanici["id"]
        sess["kullanici_adi"] = kullanici["kullanici_adi"]

    yanit = client.get("/uyeler")
    assert yanit.status_code == 200
    assert "@Hawkaye" in yanit.get_data(as_text=True)
