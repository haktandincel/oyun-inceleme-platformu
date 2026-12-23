from app import app


def test_giris_sayfasi_aciliyor():
    client = app.test_client()
    yanit = client.get("/giris")
    assert yanit.status_code == 200


def test_kayit_sayfasi_aciliyor():
    client = app.test_client()
    yanit = client.get("/kayit")
    assert yanit.status_code == 200
