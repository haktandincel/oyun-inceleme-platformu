from werkzeug.security import check_password_hash, generate_password_hash

from db import (
    kullanici_bul,
    kullanici_ekle,
    oyun_listeden_sil,
    oyun_listeye_kaydet,
    profil_bilgilerini_guncelle,
)


def kayit_isle(ad, kullanici_adi, email, sifre, sifre_tekrar):

    if not all([ad, kullanici_adi, email, sifre, sifre_tekrar]):
        return False, "Lütfen tüm alanları doldurunuz."

    if sifre != sifre_tekrar:
        return False, "Şifreler eşleşmiyor."

    if len(sifre) < 8:
        return False, "Şifre en az 8 karakter olmalıdır."

    if "@" not in email or "." not in email:
        return False, "Geçersiz e-posta adresi."

    if kullanici_bul(kullanici_adi):
        return False, "Bu kullanıcı adı zaten alınmış."

    sifre_hash = generate_password_hash(sifre)

    sonuc = kullanici_ekle(ad, kullanici_adi, email, sifre_hash)

    if sonuc:
        return True, "Kayıt başarılı! Aramıza hoş geldin."

    return False, "Bu kullanıcı adı veya e-posta zaten kayıtlı."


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
