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


def test_kayit_dogrulama_maili_gonderir_ve_kod_ile_dogrular(monkeypatch, tmp_path):
    from db import kullanici_bul, tablo_olustur

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_dogrulama.db"))
    tablo_olustur()

    gonderilen = {}

    def sahte_mail_gonder(alici_email, ad, dogrulama_kodu, dogrulama_linki):
        gonderilen["email"] = alici_email
        gonderilen["ad"] = ad
        gonderilen["kod"] = dogrulama_kodu
        gonderilen["link"] = dogrulama_linki
        return True, None

    monkeypatch.setattr("app.dogrulama_maili_gonder", sahte_mail_gonder)

    client = app.test_client()
    kayit_yanit = client.post(
        "/kayit",
        data={
            "ad": "Test Oyuncu",
            "kullanici_adi": "testoyuncu",
            "email": "test@ornek.com",
            "sifre": "gizlisifre123",
            "sifre_tekrar": "gizlisifre123",
        },
        follow_redirects=False,
    )
    assert kayit_yanit.status_code == 302
    assert "/email-dogrula" in kayit_yanit.headers["Location"]
    assert gonderilen["email"] == "test@ornek.com"
    assert len(gonderilen["kod"]) == 6

    kullanici = kullanici_bul("testoyuncu")
    assert kullanici is not None
    assert kullanici["email_dogrulandi"] == 0

    giris_engelli = client.post(
        "/giris",
        data={"kullanici_adi": "testoyuncu", "sifre": "gizlisifre123"},
        follow_redirects=False,
    )
    assert giris_engelli.status_code == 302
    assert "/email-dogrula" in giris_engelli.headers["Location"]

    yanlis_kod = client.post(
        "/email-dogrula",
        data={"email": "test@ornek.com", "kod": "000000"},
        follow_redirects=False,
    )
    assert yanlis_kod.status_code == 200
    assert kullanici_bul("testoyuncu")["email_dogrulandi"] == 0

    dogru_kod = client.post(
        "/email-dogrula",
        data={"email": "test@ornek.com", "kod": gonderilen["kod"]},
        follow_redirects=False,
    )
    assert dogru_kod.status_code == 302
    assert "/giris" in dogru_kod.headers["Location"]
    assert kullanici_bul("testoyuncu")["email_dogrulandi"] == 1

    giris_basarili = client.post(
        "/giris",
        data={"kullanici_adi": "testoyuncu", "sifre": "gizlisifre123"},
        follow_redirects=False,
    )
    assert giris_basarili.status_code == 302
    assert giris_basarili.headers["Location"].endswith("/")


def test_email_link_ile_dogrulama(monkeypatch, tmp_path):
    from db import kullanici_bul, tablo_olustur

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_link.db"))
    tablo_olustur()

    gonderilen = {}

    def sahte_mail_gonder(alici_email, ad, dogrulama_kodu, dogrulama_linki):
        gonderilen["link"] = dogrulama_linki
        return True, None

    monkeypatch.setattr("app.dogrulama_maili_gonder", sahte_mail_gonder)

    client = app.test_client()
    client.post(
        "/kayit",
        data={
            "ad": "Link Oyuncu",
            "kullanici_adi": "linkoyuncu",
            "email": "link@ornek.com",
            "sifre": "gizlisifre123",
            "sifre_tekrar": "gizlisifre123",
        },
    )

    token = gonderilen["link"].rstrip("/").split("/")[-1]
    link_yanit = client.get(f"/email-dogrula/{token}", follow_redirects=False)
    assert link_yanit.status_code == 302
    assert "/giris" in link_yanit.headers["Location"]
    assert kullanici_bul("linkoyuncu")["email_dogrulandi"] == 1

    tekrar_link = client.get(f"/email-dogrula/{token}", follow_redirects=False)
    assert tekrar_link.status_code == 302
    assert "/email-dogrula" in tekrar_link.headers["Location"]


def test_suresi_dolmus_kod_ve_tekrar_gonder(monkeypatch, tmp_path):
    from datetime import UTC, datetime, timedelta

    from db import dogrulama_bilgisi_guncelle, kullanici_bul, tablo_olustur

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_tekrar.db"))
    tablo_olustur()

    gonderilen_kodlar = []

    def sahte_mail_gonder(alici_email, ad, dogrulama_kodu, dogrulama_linki):
        gonderilen_kodlar.append(dogrulama_kodu)
        return True, None

    monkeypatch.setattr("app.dogrulama_maili_gonder", sahte_mail_gonder)

    client = app.test_client()
    client.post(
        "/kayit",
        data={
            "ad": "Tekrar Oyuncu",
            "kullanici_adi": "tekraroyuncu",
            "email": "tekrar@ornek.com",
            "sifre": "gizlisifre123",
            "sifre_tekrar": "gizlisifre123",
        },
    )

    kullanici = kullanici_bul("tekraroyuncu")
    gecmis = (datetime.now(UTC) - timedelta(minutes=20)).isoformat()
    dogrulama_bilgisi_guncelle(
        kullanici["id"],
        kullanici["dogrulama_kodu"],
        kullanici["dogrulama_token"],
        gecmis,
        gecmis,
    )

    suresi_dolmus = client.post(
        "/email-dogrula",
        data={"email": "tekrar@ornek.com", "kod": gonderilen_kodlar[0]},
        follow_redirects=False,
    )
    assert suresi_dolmus.status_code == 200
    assert kullanici_bul("tekraroyuncu")["email_dogrulandi"] == 0

    tekrar_yanit = client.post(
        "/email-dogrula/tekrar-gonder",
        data={"email": "tekrar@ornek.com"},
        follow_redirects=False,
    )
    assert tekrar_yanit.status_code == 302
    assert len(gonderilen_kodlar) == 2

    hemen_tekrar = client.post(
        "/email-dogrula/tekrar-gonder",
        data={"email": "tekrar@ornek.com"},
        follow_redirects=False,
    )
    assert hemen_tekrar.status_code == 302
    assert len(gonderilen_kodlar) == 2

    yeni_kod_yanit = client.post(
        "/email-dogrula",
        data={"email": "tekrar@ornek.com", "kod": gonderilen_kodlar[1]},
        follow_redirects=False,
    )
    assert yeni_kod_yanit.status_code == 302
    assert "/giris" in yeni_kod_yanit.headers["Location"]
    assert kullanici_bul("tekraroyuncu")["email_dogrulandi"] == 1


def test_mail_gonderilemezse_kayit_geri_alinir(monkeypatch, tmp_path):
    from db import kullanici_bul, tablo_olustur

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_rollback.db"))
    tablo_olustur()

    monkeypatch.setattr(
        "app.dogrulama_maili_gonder",
        lambda *args, **kwargs: (False, "SMTP bağlantı hatası"),
    )

    client = app.test_client()
    yanit = client.post(
        "/kayit",
        data={
            "ad": "Hata Oyuncu",
            "kullanici_adi": "hataoyuncu",
            "email": "hata@ornek.com",
            "sifre": "gizlisifre123",
            "sifre_tekrar": "gizlisifre123",
        },
        follow_redirects=False,
    )
    assert yanit.status_code == 200
    assert "SMTP bağlantı hatası" in yanit.get_data(as_text=True)
    assert kullanici_bul("hataoyuncu") is None


def test_sifremi_unuttum_sayfasi_ve_giris_linki():
    client = app.test_client()
    giris_yanit = client.get("/giris")
    assert giris_yanit.status_code == 200
    assert "/sifremi-unuttum" in giris_yanit.get_data(as_text=True)

    unuttum_yanit = client.get("/sifremi-unuttum")
    assert unuttum_yanit.status_code == 200


def test_sifre_sifirlama_kod_ile_calisir(monkeypatch, tmp_path):
    from db import kullanici_bul, kullanici_email_dogrula, tablo_olustur
    from logic import kayit_isle

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_sifre_kod.db"))
    tablo_olustur()
    kayit_isle(
        "Kod Oyuncu", "kodoyuncu", "kod@ornek.com", "eskisifre123", "eskisifre123"
    )
    kullanici_email_dogrula(kullanici_bul("kodoyuncu")["id"])

    gonderilen = {}

    def sahte_sifirlama_maili(alici_email, ad, sifirlama_kodu, sifirlama_linki):
        gonderilen["email"] = alici_email
        gonderilen["kod"] = sifirlama_kodu
        gonderilen["link"] = sifirlama_linki
        return True, None

    monkeypatch.setattr("app.sifre_sifirlama_maili_gonder", sahte_sifirlama_maili)

    client = app.test_client()
    talep = client.post(
        "/sifremi-unuttum",
        data={"email": "kod@ornek.com"},
        follow_redirects=False,
    )
    assert talep.status_code == 302
    assert "/sifre-sifirla" in talep.headers["Location"]
    assert gonderilen["email"] == "kod@ornek.com"
    assert len(gonderilen["kod"]) == 6

    yanlis_kod = client.post(
        "/sifre-sifirla",
        data={
            "email": "kod@ornek.com",
            "kod": "000000",
            "yeni_sifre": "yenisifre123",
            "yeni_sifre_tekrar": "yenisifre123",
        },
        follow_redirects=False,
    )
    assert yanlis_kod.status_code == 200

    uyusmayan_sifre = client.post(
        "/sifre-sifirla",
        data={
            "email": "kod@ornek.com",
            "kod": gonderilen["kod"],
            "yeni_sifre": "yenisifre123",
            "yeni_sifre_tekrar": "farklisifre123",
        },
        follow_redirects=False,
    )
    assert uyusmayan_sifre.status_code == 200

    basarili = client.post(
        "/sifre-sifirla",
        data={
            "email": "kod@ornek.com",
            "kod": gonderilen["kod"],
            "yeni_sifre": "yenisifre123",
            "yeni_sifre_tekrar": "yenisifre123",
        },
        follow_redirects=False,
    )
    assert basarili.status_code == 302
    assert "/giris" in basarili.headers["Location"]

    eski_giris = client.post(
        "/giris",
        data={"kullanici_adi": "kodoyuncu", "sifre": "eskisifre123"},
        follow_redirects=False,
    )
    assert eski_giris.status_code == 200

    yeni_giris = client.post(
        "/giris",
        data={"kullanici_adi": "kodoyuncu", "sifre": "yenisifre123"},
        follow_redirects=False,
    )
    assert yeni_giris.status_code == 302
    assert yeni_giris.headers["Location"].endswith("/")


def test_sifre_sifirlama_link_ile_calisir(monkeypatch, tmp_path):
    from db import kullanici_bul, kullanici_email_dogrula, tablo_olustur
    from logic import kayit_isle

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_sifre_link.db"))
    tablo_olustur()
    kayit_isle(
        "Link Şifre", "linksifre", "linksifre@ornek.com", "eskisifre123", "eskisifre123"
    )
    kullanici_email_dogrula(kullanici_bul("linksifre")["id"])

    gonderilen = {}

    def sahte_sifirlama_maili(alici_email, ad, sifirlama_kodu, sifirlama_linki):
        gonderilen["link"] = sifirlama_linki
        return True, None

    monkeypatch.setattr("app.sifre_sifirlama_maili_gonder", sahte_sifirlama_maili)

    client = app.test_client()
    client.post("/sifremi-unuttum", data={"email": "linksifre@ornek.com"})

    token = gonderilen["link"].rstrip("/").split("/")[-1]
    form_yanit = client.get(f"/sifre-sifirla/{token}")
    assert form_yanit.status_code == 200

    guncelle = client.post(
        f"/sifre-sifirla/{token}",
        data={"yeni_sifre": "yepyeni1234", "yeni_sifre_tekrar": "yepyeni1234"},
        follow_redirects=False,
    )
    assert guncelle.status_code == 302
    assert "/giris" in guncelle.headers["Location"]

    tekrar_link = client.get(f"/sifre-sifirla/{token}", follow_redirects=False)
    assert tekrar_link.status_code == 302
    assert "/sifremi-unuttum" in tekrar_link.headers["Location"]

    giris_yanit = client.post(
        "/giris",
        data={"kullanici_adi": "linksifre", "sifre": "yepyeni1234"},
        follow_redirects=False,
    )
    assert giris_yanit.status_code == 302
    assert giris_yanit.headers["Location"].endswith("/")


def test_sifre_sifirlama_bekleme_suresi_ve_olmayan_email(monkeypatch, tmp_path):
    from datetime import UTC, datetime, timedelta

    from db import (
        kullanici_bul,
        kullanici_email_dogrula,
        sifre_sifirlama_bilgisi_guncelle,
        tablo_olustur,
    )
    from logic import kayit_isle

    monkeypatch.setattr("db.DB_YOLU", str(tmp_path / "test_sifre_limit.db"))
    tablo_olustur()
    kayit_isle(
        "Limit Oyuncu", "limitoyuncu", "limit@ornek.com", "eskisifre123", "eskisifre123"
    )
    kullanici_email_dogrula(kullanici_bul("limitoyuncu")["id"])

    gonderim_sayisi = []

    def sahte_sifirlama_maili(alici_email, ad, sifirlama_kodu, sifirlama_linki):
        gonderim_sayisi.append(sifirlama_kodu)
        return True, None

    monkeypatch.setattr("app.sifre_sifirlama_maili_gonder", sahte_sifirlama_maili)

    client = app.test_client()
    olmayan = client.post(
        "/sifremi-unuttum",
        data={"email": "yokboylebiri@ornek.com"},
        follow_redirects=False,
    )
    assert olmayan.status_code == 302
    assert "/sifre-sifirla" in olmayan.headers["Location"]
    assert len(gonderim_sayisi) == 0

    ilk_talep = client.post(
        "/sifremi-unuttum",
        data={"email": "limit@ornek.com"},
        follow_redirects=False,
    )
    assert ilk_talep.status_code == 302
    assert len(gonderim_sayisi) == 1

    hemen_ikinci = client.post(
        "/sifremi-unuttum",
        data={"email": "limit@ornek.com"},
        follow_redirects=False,
    )
    assert hemen_ikinci.status_code == 200
    assert len(gonderim_sayisi) == 1

    kullanici = kullanici_bul("limitoyuncu")
    gecmis = (datetime.now(UTC) - timedelta(minutes=20)).isoformat()
    sifre_sifirlama_bilgisi_guncelle(
        kullanici["id"],
        kullanici["sifre_sifirlama_kodu"],
        kullanici["sifre_sifirlama_token"],
        gecmis,
        gecmis,
    )

    suresi_dolmus = client.post(
        "/sifre-sifirla",
        data={
            "email": "limit@ornek.com",
            "kod": gonderim_sayisi[0],
            "yeni_sifre": "yenisifre123",
            "yeni_sifre_tekrar": "yenisifre123",
        },
        follow_redirects=False,
    )
    assert suresi_dolmus.status_code == 200
