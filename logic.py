from werkzeug.security import check_password_hash, generate_password_hash

from db import kullanici_bul, kullanici_ekle


def kayit_isle(ad,kullanici_adi,email,sifre,sifre_tekrar):

    if not all([ad,kullanici_adi,email,sifre,sifre_tekrar]):
        return False, "Lütfen tüm alanları doldurunuz."

    if sifre !=sifre_tekrar:
        return False, "Şifreler eşleşmiyor."

    if len(sifre)<8:
        return False,"Şifre en az 8 karakter olmalıdır."

    if "@" not in email or "." not in email:
        return False,"Geçersiz e-posta adresi."

    if kullanici_bul(kullanici_adi):
        return False,"Bu kullanıcı adı zaten alınmış."

    sifre_hash = generate_password_hash(sifre)

    # Veritabanına kayıt
    sonuc = kullanici_ekle(
        ad,
        kullanici_adi,
        email,
        sifre_hash
    )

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

