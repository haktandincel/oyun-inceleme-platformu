import os
import sqlite3

DB_YOLU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "oyun_platformu.db")


def baglanti_olustur():
    conn = sqlite3.connect(DB_YOLU)
    conn.row_factory = sqlite3.Row
    return conn


def tablo_olustur():
    conn = baglanti_olustur()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS kullanicilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL,
            kullanici_adi TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            sifre TEXT NOT NULL,
            biyografi TEXT DEFAULT '',
            profil_foto TEXT DEFAULT '',
            kapak_arkaplan_url TEXT DEFAULT '',
            email_dogrulandi INTEGER NOT NULL DEFAULT 1,
            dogrulama_kodu TEXT DEFAULT '',
            dogrulama_token TEXT DEFAULT '',
            dogrulama_son_tarih TEXT DEFAULT '',
            dogrulama_gonderim_tarihi TEXT DEFAULT '',
            sifre_sifirlama_kodu TEXT DEFAULT '',
            sifre_sifirlama_token TEXT DEFAULT '',
            sifre_sifirlama_son_tarih TEXT DEFAULT '',
            sifre_sifirlama_gonderim_tarihi TEXT DEFAULT ''
        )
    """)

    sutunlar = [
        satir["name"]
        for satir in conn.execute("PRAGMA table_info(kullanicilar)").fetchall()
    ]
    ek_kolonlar = [
        ("biyografi", "TEXT DEFAULT ''"),
        ("profil_foto", "TEXT DEFAULT ''"),
        ("kapak_arkaplan_url", "TEXT DEFAULT ''"),
        ("email_dogrulandi", "INTEGER NOT NULL DEFAULT 1"),
        ("dogrulama_kodu", "TEXT DEFAULT ''"),
        ("dogrulama_token", "TEXT DEFAULT ''"),
        ("dogrulama_son_tarih", "TEXT DEFAULT ''"),
        ("dogrulama_gonderim_tarihi", "TEXT DEFAULT ''"),
        ("sifre_sifirlama_kodu", "TEXT DEFAULT ''"),
        ("sifre_sifirlama_token", "TEXT DEFAULT ''"),
        ("sifre_sifirlama_son_tarih", "TEXT DEFAULT ''"),
        ("sifre_sifirlama_gonderim_tarihi", "TEXT DEFAULT ''"),
    ]
    for kolon, tanim in ek_kolonlar:
        if kolon not in sutunlar:
            conn.execute(f"ALTER TABLE kullanicilar ADD COLUMN {kolon} {tanim}")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS oyun_listeleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER NOT NULL,
            oyun_id INTEGER NOT NULL,
            oyun_adi TEXT NOT NULL,
            kapak_url TEXT,
            yil INTEGER,
            durum TEXT NOT NULL,
            eklenme_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id),
            UNIQUE (kullanici_id, oyun_id)
        )
    """)

    conn.commit()
    conn.close()


def kullanici_ekle(
    ad,
    kullanici_adi,
    email,
    sifre,
    email_dogrulandi=0,
    dogrulama_kodu="",
    dogrulama_token="",
    dogrulama_son_tarih="",
    dogrulama_gonderim_tarihi="",
):
    conn = baglanti_olustur()

    try:
        conn.execute(
            """
            INSERT INTO kullanicilar (
                ad,
                kullanici_adi,
                email,
                sifre,
                email_dogrulandi,
                dogrulama_kodu,
                dogrulama_token,
                dogrulama_son_tarih,
                dogrulama_gonderim_tarihi
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                ad,
                kullanici_adi,
                email,
                sifre,
                email_dogrulandi,
                dogrulama_kodu,
                dogrulama_token,
                dogrulama_son_tarih,
                dogrulama_gonderim_tarihi,
            ),
        )

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


def email_ile_kullanici_bul(email):
    conn = baglanti_olustur()
    kullanici = conn.execute(
        """
        SELECT * FROM kullanicilar
        WHERE LOWER(email) = LOWER(?)
        """,
        (email,),
    ).fetchone()
    conn.close()
    return kullanici


def dogrulama_token_ile_kullanici_bul(token):
    conn = baglanti_olustur()
    kullanici = conn.execute(
        """
        SELECT * FROM kullanicilar
        WHERE dogrulama_token = ? AND dogrulama_token != ''
        """,
        (token,),
    ).fetchone()
    conn.close()
    return kullanici


def dogrulama_bilgisi_guncelle(
    kullanici_id,
    dogrulama_kodu,
    dogrulama_token,
    dogrulama_son_tarih,
    dogrulama_gonderim_tarihi,
):
    conn = baglanti_olustur()
    try:
        conn.execute(
            """
            UPDATE kullanicilar
            SET dogrulama_kodu = ?,
                dogrulama_token = ?,
                dogrulama_son_tarih = ?,
                dogrulama_gonderim_tarihi = ?
            WHERE id = ?
            """,
            (
                dogrulama_kodu,
                dogrulama_token,
                dogrulama_son_tarih,
                dogrulama_gonderim_tarihi,
                kullanici_id,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def kullanici_email_dogrula(kullanici_id):
    conn = baglanti_olustur()
    try:
        conn.execute(
            """
            UPDATE kullanicilar
            SET email_dogrulandi = 1,
                dogrulama_kodu = '',
                dogrulama_token = '',
                dogrulama_son_tarih = ''
            WHERE id = ?
            """,
            (kullanici_id,),
        )
        conn.commit()
    finally:
        conn.close()


def kullanici_sil(kullanici_id):
    conn = baglanti_olustur()
    try:
        conn.execute("DELETE FROM kullanicilar WHERE id = ?", (kullanici_id,))
        conn.commit()
    finally:
        conn.close()


def sifre_sifirlama_bilgisi_guncelle(
    kullanici_id,
    sifirlama_kodu,
    sifirlama_token,
    sifirlama_son_tarih,
    sifirlama_gonderim_tarihi,
):
    conn = baglanti_olustur()
    try:
        conn.execute(
            """
            UPDATE kullanicilar
            SET sifre_sifirlama_kodu = ?,
                sifre_sifirlama_token = ?,
                sifre_sifirlama_son_tarih = ?,
                sifre_sifirlama_gonderim_tarihi = ?
            WHERE id = ?
            """,
            (
                sifirlama_kodu,
                sifirlama_token,
                sifirlama_son_tarih,
                sifirlama_gonderim_tarihi,
                kullanici_id,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def sifre_sifirlama_token_ile_kullanici_bul(token):
    conn = baglanti_olustur()
    kullanici = conn.execute(
        """
        SELECT * FROM kullanicilar
        WHERE sifre_sifirlama_token = ? AND sifre_sifirlama_token != ''
        """,
        (token,),
    ).fetchone()
    conn.close()
    return kullanici


def kullanici_sifre_guncelle(kullanici_id, yeni_sifre_hash):
    conn = baglanti_olustur()
    try:
        conn.execute(
            """
            UPDATE kullanicilar
            SET sifre = ?,
                email_dogrulandi = 1,
                sifre_sifirlama_kodu = '',
                sifre_sifirlama_token = '',
                sifre_sifirlama_son_tarih = '',
                sifre_sifirlama_gonderim_tarihi = ''
            WHERE id = ?
            """,
            (yeni_sifre_hash, kullanici_id),
        )
        conn.commit()
    finally:
        conn.close()


def kullanici_bul(kullanici_adi):
    conn = baglanti_olustur()

    kullanici = conn.execute(
        """
        SELECT * FROM kullanicilar
        WHERE kullanici_adi = ?
    """,
        (kullanici_adi,),
    ).fetchone()

    conn.close()
    print(f"Bulunan kullanıcı: {kullanici}")
    return kullanici


def kullanici_id_ile_bul(kullanici_id):
    conn = baglanti_olustur()
    kullanici = conn.execute(
        "SELECT * FROM kullanicilar WHERE id = ?",
        (kullanici_id,),
    ).fetchone()
    conn.close()
    return kullanici


def profil_bilgilerini_guncelle(
    kullanici_id, ad, biyografi, profil_foto="", kapak_arkaplan_url=""
):
    conn = baglanti_olustur()
    try:
        conn.execute(
            """
            UPDATE kullanicilar
            SET ad = ?, biyografi = ?, profil_foto = ?, kapak_arkaplan_url = ?
            WHERE id = ?
            """,
            (ad, biyografi, profil_foto, kapak_arkaplan_url, kullanici_id),
        )
        conn.commit()
    finally:
        conn.close()


def oyun_listeye_kaydet(kullanici_id, oyun_id, oyun_adi, kapak_url, yil, durum):
    conn = baglanti_olustur()
    try:
        conn.execute(
            """
            INSERT INTO oyun_listeleri
                (kullanici_id, oyun_id, oyun_adi, kapak_url, yil, durum)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(kullanici_id, oyun_id) DO UPDATE SET
                oyun_adi = excluded.oyun_adi,
                kapak_url = excluded.kapak_url,
                yil = excluded.yil,
                durum = excluded.durum,
                eklenme_tarihi = CURRENT_TIMESTAMP
            """,
            (kullanici_id, oyun_id, oyun_adi, kapak_url, yil, durum),
        )
        conn.commit()
    finally:
        conn.close()


def oyun_listeden_sil(kullanici_id, oyun_id):
    conn = baglanti_olustur()
    try:
        conn.execute(
            "DELETE FROM oyun_listeleri WHERE kullanici_id = ? AND oyun_id = ?",
            (kullanici_id, oyun_id),
        )
        conn.commit()
    finally:
        conn.close()


def kullanici_oyun_durumu_getir(kullanici_id, oyun_id):
    conn = baglanti_olustur()
    kayit = conn.execute(
        "SELECT durum FROM oyun_listeleri WHERE kullanici_id = ? AND oyun_id = ?",
        (kullanici_id, oyun_id),
    ).fetchone()
    conn.close()
    return kayit["durum"] if kayit else None


def kullanici_oyun_listesini_getir(kullanici_id):
    conn = baglanti_olustur()
    kayitlar = conn.execute(
        """
        SELECT oyun_id, oyun_adi, kapak_url, yil, durum, eklenme_tarihi
        FROM oyun_listeleri
        WHERE kullanici_id = ?
        ORDER BY eklenme_tarihi DESC
        """,
        (kullanici_id,),
    ).fetchall()
    conn.close()
    return kayitlar


def uyeleri_listele(arama=""):
    conn = baglanti_olustur()
    if arama:
        desen = f"%{arama}%"
        uyeler = conn.execute(
            """
                SELECT
                k.id,
                k.ad,
                k.kullanici_adi,
                k.biyografi,
                k.profil_foto,
                COUNT(l.id) AS oyun_sayisi
            FROM kullanicilar k
            LEFT JOIN oyun_listeleri l ON l.kullanici_id = k.id
            WHERE k.kullanici_adi LIKE ? OR k.ad LIKE ?
            GROUP BY k.id
            ORDER BY oyun_sayisi DESC, k.id DESC
            """,
            (desen, desen),
        ).fetchall()
    else:
        uyeler = conn.execute(
            """
            SELECT
                k.id,
                k.ad,
                k.kullanici_adi,
                k.biyografi,
                k.profil_foto,
                COUNT(l.id) AS oyun_sayisi
            FROM kullanicilar k
            LEFT JOIN oyun_listeleri l ON l.kullanici_id = k.id
            GROUP BY k.id
            ORDER BY oyun_sayisi DESC, k.id DESC
            """
        ).fetchall()
    conn.close()
    return uyeler
