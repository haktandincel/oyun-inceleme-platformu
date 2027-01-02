import re
import secrets
from datetime import UTC, datetime, timedelta

from werkzeug.security import check_password_hash, generate_password_hash

from db import (
    dogrulama_bilgisi_guncelle,
    dogrulama_token_ile_kullanici_bul,
    email_ile_kullanici_bul,
    kullanici_bul,
    kullanici_ekle,
    kullanici_email_dogrula,
    kullanici_sifre_guncelle,
    oyun_listeden_sil,
    oyun_listeye_kaydet,
    profil_bilgilerini_guncelle,
    sifre_sifirlama_bilgisi_guncelle,
    sifre_sifirlama_token_ile_kullanici_bul,
)

EMAIL_DESENI = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DOGRULAMA_SURESI_DAKIKA = 15
TEKRAR_GONDERIM_BEKLEME_SANIYE = 60


def _tarih_cozumle(tarih_metni):
    if not tarih_metni:
        return None
    try:
        tarih = datetime.fromisoformat(tarih_metni)
    except ValueError:
        return None
    if tarih.tzinfo is None:
        return tarih.replace(tzinfo=UTC)
    return tarih


def _yeni_dogrulama_verisi_uret():
    kod = f"{secrets.randbelow(900000) + 100000}"
    token = secrets.token_urlsafe(32)
    simdi = datetime.now(UTC)
    son_tarih = (simdi + timedelta(minutes=DOGRULAMA_SURESI_DAKIKA)).isoformat()
    gonderim_tarihi = simdi.isoformat()
    return kod, token, son_tarih, gonderim_tarihi


def kayit_isle(ad, kullanici_adi, email, sifre, sifre_tekrar):
    ad = ad.strip()
    kullanici_adi = kullanici_adi.strip()
    email = email.strip().lower()

    if not all([ad, kullanici_adi, email, sifre, sifre_tekrar]):
        return False, "Lütfen tüm alanları doldurunuz."

    if sifre != sifre_tekrar:
        return False, "Şifreler eşleşmiyor."

    if len(sifre) < 8:
        return False, "Şifre en az 8 karakter olmalıdır."

    if not EMAIL_DESENI.match(email):
        return False, "Geçersiz e-posta adresi."

    if kullanici_bul(kullanici_adi):
        return False, "Bu kullanıcı adı zaten alınmış."

    if email_ile_kullanici_bul(email):
        return False, "Bu e-posta adresi zaten kayıtlı."

    sifre_hash = generate_password_hash(sifre)
    kod, token, son_tarih, gonderim_tarihi = _yeni_dogrulama_verisi_uret()

    sonuc = kullanici_ekle(
        ad,
        kullanici_adi,
        email,
        sifre_hash,
        email_dogrulandi=0,
        dogrulama_kodu=kod,
        dogrulama_token=token,
        dogrulama_son_tarih=son_tarih,
        dogrulama_gonderim_tarihi=gonderim_tarihi,
    )

    if sonuc:
        return (
            True,
            "Kayıt oluşturuldu! Devam etmek için e-posta adresinize gönderilen doğrulama kodunu giriniz.",
        )

    return False, "Bu kullanıcı adı veya e-posta zaten kayıtlı."


def email_kod_dogrula(email, kod):
    email = email.strip().lower()
    kod = kod.strip()

    if not email or not kod:
        return False, "Lütfen e-posta adresinizi ve 6 haneli doğrulama kodunu giriniz."

    if len(kod) != 6 or not kod.isdigit():
        return False, "Doğrulama kodu 6 haneli bir sayı olmalıdır."

    kullanici = email_ile_kullanici_bul(email)
    if kullanici is None:
        return False, "Bu e-posta adresine ait hesap bulunamadı."

    if kullanici["email_dogrulandi"]:
        return True, "E-posta adresiniz zaten doğrulanmış. Giriş yapabilirsiniz."

    son_tarih = _tarih_cozumle(kullanici["dogrulama_son_tarih"])
    if son_tarih is None or datetime.now(UTC) > son_tarih:
        return False, "Doğrulama kodunun süresi dolmuş. Lütfen yeni kod isteyiniz."

    kayitli_kod = kullanici["dogrulama_kodu"] or ""
    if not kayitli_kod or not secrets.compare_digest(kayitli_kod, kod):
        return False, "Doğrulama kodu hatalı. Lütfen kontrol edip tekrar deneyiniz."

    kullanici_email_dogrula(kullanici["id"])
    return True, "E-posta adresiniz başarıyla doğrulandı! Artık giriş yapabilirsiniz."


def email_token_dogrula(token):
    token = token.strip()
    if not token:
        return False, "Doğrulama bağlantısı geçersiz."

    kullanici = dogrulama_token_ile_kullanici_bul(token)
    if kullanici is None:
        return False, "Doğrulama bağlantısı geçersiz veya daha önce kullanılmış."

    if kullanici["email_dogrulandi"]:
        return True, "E-posta adresiniz zaten doğrulanmış. Giriş yapabilirsiniz."

    son_tarih = _tarih_cozumle(kullanici["dogrulama_son_tarih"])
    if son_tarih is None or datetime.now(UTC) > son_tarih:
        return (
            False,
            "Doğrulama bağlantısının süresi dolmuş. Lütfen yeni doğrulama kodu isteyiniz.",
        )

    kullanici_email_dogrula(kullanici["id"])
    return True, "E-posta adresiniz başarıyla doğrulandı! Artık giriş yapabilirsiniz."


def dogrulama_kodu_yenile(email):
    email = email.strip().lower()
    if not email:
        return False, "Lütfen e-posta adresinizi giriniz.", None

    kullanici = email_ile_kullanici_bul(email)
    if kullanici is None:
        return False, "Bu e-posta adresine ait hesap bulunamadı.", None

    if kullanici["email_dogrulandi"]:
        return False, "Bu hesap zaten doğrulanmış. Giriş yapabilirsiniz.", None

    son_gonderim = _tarih_cozumle(kullanici["dogrulama_gonderim_tarihi"])
    if son_gonderim is not None:
        gecen_saniye = (datetime.now(UTC) - son_gonderim).total_seconds()
        if gecen_saniye < TEKRAR_GONDERIM_BEKLEME_SANIYE:
            kalan = max(1, int(TEKRAR_GONDERIM_BEKLEME_SANIYE - gecen_saniye))
            return (
                False,
                f"Yeni kod istemek için lütfen {kalan} saniye bekleyiniz.",
                None,
            )

    kod, token, son_tarih, gonderim_tarihi = _yeni_dogrulama_verisi_uret()
    dogrulama_bilgisi_guncelle(kullanici["id"], kod, token, son_tarih, gonderim_tarihi)
    return (
        True,
        "Yeni doğrulama kodu oluşturuldu.",
        {
            "ad": kullanici["ad"],
            "email": kullanici["email"],
            "kod": kod,
            "token": token,
        },
    )


def sifre_sifirlama_talebi_olustur(email):
    email = email.strip().lower()
    if not email:
        return False, "Lütfen e-posta adresinizi giriniz.", None

    if not EMAIL_DESENI.match(email):
        return False, "Geçersiz e-posta adresi.", None

    genel_mesaj = (
        "Eğer bu e-posta adresi sistemde kayıtlıysa şifre sıfırlama kodu "
        "ve bağlantısı gönderildi."
    )

    kullanici = email_ile_kullanici_bul(email)
    if kullanici is None:
        return True, genel_mesaj, None

    son_gonderim = _tarih_cozumle(kullanici["sifre_sifirlama_gonderim_tarihi"])
    if son_gonderim is not None:
        gecen_saniye = (datetime.now(UTC) - son_gonderim).total_seconds()
        if gecen_saniye < TEKRAR_GONDERIM_BEKLEME_SANIYE:
            kalan = max(1, int(TEKRAR_GONDERIM_BEKLEME_SANIYE - gecen_saniye))
            return (
                False,
                f"Yeni sıfırlama kodu istemek için lütfen {kalan} saniye bekleyiniz.",
                None,
            )

    kod, token, son_tarih, gonderim_tarihi = _yeni_dogrulama_verisi_uret()
    sifre_sifirlama_bilgisi_guncelle(
        kullanici["id"], kod, token, son_tarih, gonderim_tarihi
    )
    return (
        True,
        genel_mesaj,
        {
            "ad": kullanici["ad"],
            "email": kullanici["email"],
            "kod": kod,
            "token": token,
        },
    )


def sifre_sifirlama_token_gecerli_mi(token):
    token = token.strip()
    if not token:
        return False, "Şifre sıfırlama bağlantısı geçersiz.", None

    kullanici = sifre_sifirlama_token_ile_kullanici_bul(token)
    if kullanici is None:
        return (
            False,
            "Şifre sıfırlama bağlantısı geçersiz veya daha önce kullanılmış.",
            None,
        )

    son_tarih = _tarih_cozumle(kullanici["sifre_sifirlama_son_tarih"])
    if son_tarih is None or datetime.now(UTC) > son_tarih:
        return (
            False,
            "Şifre sıfırlama bağlantısının süresi dolmuş. Lütfen yeni talep oluşturun.",
            None,
        )

    return True, None, kullanici


def _yeni_sifre_kontrol(yeni_sifre, yeni_sifre_tekrar):
    if not all([yeni_sifre, yeni_sifre_tekrar]):
        return False, "Lütfen yeni şifre alanlarını doldurunuz."

    if yeni_sifre != yeni_sifre_tekrar:
        return False, "Şifreler eşleşmiyor."

    if len(yeni_sifre) < 8:
        return False, "Şifre en az 8 karakter olmalıdır."

    return True, None


def sifre_sifirla_kod_ile(email, kod, yeni_sifre, yeni_sifre_tekrar):
    email = email.strip().lower()
    kod = kod.strip()

    if not email or not kod:
        return False, "Lütfen e-posta adresinizi ve 6 haneli sıfırlama kodunu giriniz."

    if len(kod) != 6 or not kod.isdigit():
        return False, "Sıfırlama kodu 6 haneli bir sayı olmalıdır."

    sifre_ok, sifre_hata = _yeni_sifre_kontrol(yeni_sifre, yeni_sifre_tekrar)
    if not sifre_ok:
        return False, sifre_hata

    kullanici = email_ile_kullanici_bul(email)
    if kullanici is None:
        return False, "Sıfırlama kodu geçersiz veya süresi dolmuş."

    son_tarih = _tarih_cozumle(kullanici["sifre_sifirlama_son_tarih"])
    if son_tarih is None or datetime.now(UTC) > son_tarih:
        return (
            False,
            "Sıfırlama kodunun süresi dolmuş. Lütfen yeni sıfırlama kodu isteyiniz.",
        )

    kayitli_kod = kullanici["sifre_sifirlama_kodu"] or ""
    if not kayitli_kod or not secrets.compare_digest(kayitli_kod, kod):
        return False, "Sıfırlama kodu hatalı. Lütfen kontrol edip tekrar deneyiniz."

    yeni_sifre_hash = generate_password_hash(yeni_sifre)
    kullanici_sifre_guncelle(kullanici["id"], yeni_sifre_hash)
    return True, "Şifreniz başarıyla güncellendi! Yeni şifrenizle giriş yapabilirsiniz."


def sifre_sifirla_token_ile(token, yeni_sifre, yeni_sifre_tekrar):
    sifre_ok, sifre_hata = _yeni_sifre_kontrol(yeni_sifre, yeni_sifre_tekrar)
    if not sifre_ok:
        return False, sifre_hata

    gecerli, hata_mesaji, kullanici = sifre_sifirlama_token_gecerli_mi(token)
    if not gecerli:
        return False, hata_mesaji

    yeni_sifre_hash = generate_password_hash(yeni_sifre)
    kullanici_sifre_guncelle(kullanici["id"], yeni_sifre_hash)
    return True, "Şifreniz başarıyla güncellendi! Yeni şifrenizle giriş yapabilirsiniz."


def giris_kontrol(kullanici_adi, sifre):
    kullanici = kullanici_bul(kullanici_adi)

    if kullanici is None:
        return False

    return check_password_hash(kullanici["sifre"], sifre)


def giris_isle(kullanici_adi, sifre):
    if not all([kullanici_adi, sifre]):
        return False, "Lütfen kullanıcı adı ve şifrenizi giriniz.", None

    kullanici = kullanici_bul(kullanici_adi)

    if kullanici is None or not check_password_hash(kullanici["sifre"], sifre):
        return False, "Kullanıcı adı veya şifre hatalı.", None

    if not kullanici["email_dogrulandi"]:
        return (
            False,
            "Giriş yapmadan önce e-posta adresinizi doğrulamanız gerekiyor.",
            kullanici,
        )

    return True, f"Giriş başarılı! Hoş geldin, {kullanici['ad']}.", kullanici


GECERLI_LISTE_DURUMLARI = {
    "oynaniyor": "Oynanıyor",
    "bitirildi": "Bitirildi",
    "oynanacak": "Oynanacak",
}


def profil_guncelle_isle(
    kullanici_id, ad, biyografi, profil_foto="", kapak_arkaplan_url=""
):
    if not ad:
        return False, "Ad alanı boş bırakılamaz."

    if len(biyografi) > 300:
        return False, "Hakkımda yazısı en fazla 300 karakter olabilir."

    if kapak_arkaplan_url and not kapak_arkaplan_url.startswith(
        "https://images.igdb.com/"
    ):
        return False, "Geçersiz arka plan görseli seçildi."

    profil_bilgilerini_guncelle(
        kullanici_id, ad, biyografi, profil_foto, kapak_arkaplan_url
    )
    return True, "Profil bilgileriniz güncellendi."


def oyun_liste_isle(kullanici_id, oyun_id, oyun_adi, kapak_url, yil, durum):
    if durum == "kaldir":
        oyun_listeden_sil(kullanici_id, oyun_id)
        return True, "Oyun listenizden çıkarıldı."

    if durum not in GECERLI_LISTE_DURUMLARI:
        return False, "Geçersiz liste durumu seçildi."

    if not oyun_adi:
        return False, "Oyun bilgisi eksik."

    oyun_listeye_kaydet(kullanici_id, oyun_id, oyun_adi, kapak_url, yil, durum)
    etiket = GECERLI_LISTE_DURUMLARI[durum]
    return True, f"'{oyun_adi}' oyununuz '{etiket}' listesine eklendi."
