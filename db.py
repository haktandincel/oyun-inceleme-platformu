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
            email_dogrulandi INTEGER NOT NULL DEFAULT 0
        )
    """)

    # Var olan veritabanına email_dogrulandi sütunu eklemek için güvenli kontrol
    kolonlar = {
        row["name"] for row in conn.execute("PRAGMA table_info(kullanicilar)").fetchall()
    }
    if "email_dogrulandi" not in kolonlar:
        conn.execute(
            "ALTER TABLE kullanicilar ADD COLUMN email_dogrulandi INTEGER NOT NULL DEFAULT 0"
        )

    conn.execute("""
        CREATE TABLE IF NOT EXISTS email_dogrulamalari (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER NOT NULL UNIQUE,
            kod_hash TEXT NOT NULL,
            son_gecerlilik TEXT NOT NULL,
            hatali_deneme INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


def kullanici_ekle(ad, kullanici_adi, email, sifre):
    conn = baglanti_olustur()

    try:
        conn.execute(
            """
            INSERT INTO kullanicilar
            (ad, kullanici_adi, email, sifre)
            VALUES (?, ?, ?, ?)
        """,
            (ad, kullanici_adi, email, sifre),
        )

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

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
    print(f"Bulunan kullanıcı: {kullanici}")  # Debugging output
    return kullanici
