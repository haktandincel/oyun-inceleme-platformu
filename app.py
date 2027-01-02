import os
import uuid

import requests
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for

from db import (
    email_ile_kullanici_bul,
    kullanici_bul,
    kullanici_id_ile_bul,
    kullanici_oyun_durumu_getir,
    kullanici_oyun_listesini_getir,
    kullanici_sil,
    tablo_olustur,
    uyeleri_listele,
)
from igdb import (
    KATEGORILER,
    get_category_games,
    get_home_categories,
    oyun_detay_getir,
    search_games_formatted,
)
from logic import (
    dogrulama_kodu_yenile,
    email_kod_dogrula,
    email_token_dogrula,
    giris_isle,
    kayit_isle,
    oyun_liste_isle,
    profil_guncelle_isle,
    sifre_sifirla_kod_ile,
    sifre_sifirla_token_ile,
    sifre_sifirlama_talebi_olustur,
    sifre_sifirlama_token_gecerli_mi,
)
from mail_servisi import (
    dogrulama_maili_gonder,
    sifre_sifirlama_maili_gonder,
)

load_dotenv()

app = Flask(__name__)
app.json.ensure_ascii = False
app.secret_key = os.getenv("SECRET_KEY", "oyun-platformu-gizli-anahtar")
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024
AVATAR_KLASORU = os.path.join(app.static_folder, "uploads", "avatarlar")
IZINLI_FOTO_UZANTILARI = {".png", ".jpg", ".jpeg", ".webp"}

tablo_olustur()


@app.get("/")
def ana_sayfa():
    if not session.get("kullanici_id"):
        return redirect(url_for("giris"))

    arama_sorgusu = request.args.get("q", "").strip()
    aktif_kategori_slug = request.args.get("kategori", "").strip()
    sirala = request.args.get("sirala", "populer").strip()
    if sirala not in ("populer", "puan", "yeni"):
        sirala = "populer"

    hata_mesaji = None
    kategori_raflari = []
    secili_kategori = None
    secili_oyunlar = []

    try:
        if arama_sorgusu:
            secili_oyunlar = search_games_formatted(arama_sorgusu, limit=24)
        elif aktif_kategori_slug:
            secili_kategori, secili_oyunlar = get_category_games(
                aktif_kategori_slug,
                sort_by=sirala,
                limit=24,
            )
            if secili_kategori is None:
                hata_mesaji = "Seçilen kategori bulunamadı."
                kategori_raflari = get_home_categories(limit_per_category=10)
                aktif_kategori_slug = ""
        else:
            kategori_raflari = get_home_categories(limit_per_category=10)
    except (requests.RequestException, ValueError, KeyError):
        hata_mesaji = "Daha Sonra Tekrar Dene. "

    return render_template(
        "ana_sayfa.html",
        kategoriler=KATEGORILER,
        kategori_raflari=kategori_raflari,
        aktif_kategori=aktif_kategori_slug,
        secili_kategori=secili_kategori,
        secili_oyunlar=secili_oyunlar,
        arama_sorgusu=arama_sorgusu,
        sirala=sirala,
        hata_mesaji=hata_mesaji,
        kullanici_adi=session.get("kullanici_adi")
        if session.get("kullanici_id")
        else None,
    )


@app.get("/oyun/<int:oyun_id>")
def oyun_detay(oyun_id):
    oyun = None
    hata_mesaji = None

    try:
        oyun = oyun_detay_getir(oyun_id)
    except (requests.RequestException, ValueError, KeyError):
        hata_mesaji = "Oyun bilgileri şu an yüklenemedi. Daha sonra tekrar deneyin."

    durum_kodu = 200
    if oyun is None and hata_mesaji is None:
        hata_mesaji = "Aradığınız oyun bulunamadı."
        durum_kodu = 404

    kullanici_id = session.get("kullanici_id")
    mevcut_liste_durumu = (
        kullanici_oyun_durumu_getir(kullanici_id, oyun_id)
        if kullanici_id and oyun
        else None
    )

    return (
        render_template(
            "oyun_detay.html",
            oyun=oyun,
            hata_mesaji=hata_mesaji,
            mevcut_liste_durumu=mevcut_liste_durumu,
            kullanici_adi=session.get("kullanici_adi") if kullanici_id else None,
        ),
        durum_kodu,
    )


@app.route("/kayit", methods=["GET", "POST"])
def kayit():
    if session.get("kullanici_id"):
        return redirect(url_for("ana_sayfa"))

    if request.method == "POST":
        ad = request.form.get("ad", "").strip()
        kullanici_adi = request.form.get("kullanici_adi", "").strip()
        email = request.form.get("email", "").strip().lower()
        sifre = request.form.get("sifre", "")
        sifre_tekrar = request.form.get("sifre_tekrar", "")

        basarili, mesaj = kayit_isle(ad, kullanici_adi, email, sifre, sifre_tekrar)

        if not basarili:
            flash(mesaj, "error")
            return render_template("kayit.html")

        kullanici = email_ile_kullanici_bul(email)
        dogrulama_linki = url_for(
            "email_link_dogrula",
            token=kullanici["dogrulama_token"],
            _external=True,
        )
        mail_gonderildi, mail_hatasi = dogrulama_maili_gonder(
            kullanici["email"],
            kullanici["ad"],
            kullanici["dogrulama_kodu"],
            dogrulama_linki,
        )

        if not mail_gonderildi:
            kullanici_sil(kullanici["id"])
            flash(mail_hatasi, "error")
            return render_template("kayit.html")

        session["dogrulanacak_email"] = kullanici["email"]
        flash(
            "Doğrulama kodu e-posta adresinize gönderildi. Lütfen gelen kutunuzu kontrol edin.",
            "success",
        )
        return redirect(url_for("email_dogrula"))

    return render_template("kayit.html")


@app.route("/email-dogrula", methods=["GET", "POST"])
def email_dogrula():
    if session.get("kullanici_id"):
        return redirect(url_for("ana_sayfa"))

    email = (
        request.form.get("email", "").strip().lower()
        or request.args.get("email", "").strip().lower()
        or session.get("dogrulanacak_email", "")
    )

    if request.method == "POST":
        kod = request.form.get("kod", "").strip()
        basarili, mesaj = email_kod_dogrula(email, kod)
        flash(mesaj, "success" if basarili else "error")

        if basarili:
            session.pop("dogrulanacak_email", None)
            return redirect(url_for("giris"))

        if email:
            session["dogrulanacak_email"] = email

    return render_template("email_dogrula.html", email=email)


@app.post("/email-dogrula/tekrar-gonder")
def email_dogrula_tekrar_gonder():
    if session.get("kullanici_id"):
        return redirect(url_for("ana_sayfa"))

    email = request.form.get("email", "").strip().lower() or session.get(
        "dogrulanacak_email", ""
    )
    basarili, mesaj, bilgi = dogrulama_kodu_yenile(email)

    if not basarili:
        flash(mesaj, "error")
        return redirect(url_for("email_dogrula"))

    dogrulama_linki = url_for(
        "email_link_dogrula", token=bilgi["token"], _external=True
    )
    mail_gonderildi, mail_hatasi = dogrulama_maili_gonder(
        bilgi["email"], bilgi["ad"], bilgi["kod"], dogrulama_linki
    )
    session["dogrulanacak_email"] = bilgi["email"]

    if mail_gonderildi:
        flash("Yeni doğrulama kodu e-posta adresinize gönderildi.", "success")
    else:
        flash(mail_hatasi, "error")

    return redirect(url_for("email_dogrula"))


@app.get("/email-dogrula/<token>")
def email_link_dogrula(token):
    basarili, mesaj = email_token_dogrula(token)
    flash(mesaj, "success" if basarili else "error")

    if basarili:
        session.pop("dogrulanacak_email", None)
        return redirect(url_for("giris"))

    return redirect(url_for("email_dogrula"))


@app.route("/giris", methods=["GET", "POST"])
def giris():
    if session.get("kullanici_id"):
        return redirect(url_for("ana_sayfa"))

    if request.method == "POST":
        kullanici_adi = request.form.get("kullanici_adi", "").strip()
        sifre = request.form.get("sifre", "")

        basarili, mesaj, kullanici = giris_isle(kullanici_adi, sifre)

        flash(mesaj, "success" if basarili else "error")

        if basarili:
            session["kullanici_id"] = kullanici["id"]
            session["kullanici_adi"] = kullanici["kullanici_adi"]
            session["ad"] = kullanici["ad"]
            return redirect(url_for("ana_sayfa"))

        if kullanici is not None and not kullanici["email_dogrulandi"]:
            session["dogrulanacak_email"] = kullanici["email"]
            return redirect(url_for("email_dogrula"))

    return render_template("giris.html")


@app.route("/cikis")
def cikis():
    session.clear()
    flash("Çıkış yapıldı.", "success")
    return redirect(url_for("giris"))


def _profil_sayfasi_hazirla(profil_kullanici, kendi_profili):
    tum_oyunlar = kullanici_oyun_listesini_getir(profil_kullanici["id"])
    gruplar = {
        "oynaniyor": [o for o in tum_oyunlar if o["durum"] == "oynaniyor"],
        "bitirildi": [o for o in tum_oyunlar if o["durum"] == "bitirildi"],
        "oynanacak": [o for o in tum_oyunlar if o["durum"] == "oynanacak"],
    }
    return render_template(
        "profil.html",
        profil_kullanici=profil_kullanici,
        kendi_profili=kendi_profili,
        tum_oyunlar=tum_oyunlar,
        gruplar=gruplar,
        kullanici_adi=session.get("kullanici_adi")
        if session.get("kullanici_id")
        else None,
    )


@app.post("/oyun/<int:oyun_id>/liste")
def oyun_listeye_ekle(oyun_id):
    kullanici_id = session.get("kullanici_id")
    if not kullanici_id:
        flash("Listeye oyun eklemek için giriş yapmalısınız.", "error")
        return redirect(url_for("giris"))

    durum = request.form.get("durum", "").strip()
    oyun_adi = request.form.get("oyun_adi", "").strip()
    kapak_url = request.form.get("kapak_url", "").strip() or None
    yil_ham = request.form.get("yil", "").strip()
    yil = int(yil_ham) if yil_ham.isdigit() else None

    basarili, mesaj = oyun_liste_isle(
        kullanici_id, oyun_id, oyun_adi, kapak_url, yil, durum
    )
    flash(mesaj, "success" if basarili else "error")

    sonraki = request.form.get("sonraki", "")
    if sonraki.startswith("/") and not sonraki.startswith("//"):
        return redirect(sonraki)
    return redirect(url_for("oyun_detay", oyun_id=oyun_id))


@app.get("/profil")
def profil():
    kullanici_id = session.get("kullanici_id")
    if not kullanici_id:
        return redirect(url_for("giris"))

    kullanici = kullanici_id_ile_bul(kullanici_id)
    if kullanici is None:
        session.clear()
        return redirect(url_for("giris"))

    return _profil_sayfasi_hazirla(kullanici, kendi_profili=True)


@app.get("/kullanici/<kullanici_adi>")
def kullanici_profil(kullanici_adi):
    hedef = kullanici_bul(kullanici_adi.strip())
    if hedef is None:
        return (
            render_template(
                "profil.html",
                profil_kullanici=None,
                hata_mesaji="Aradığınız kullanıcı bulunamadı.",
                kullanici_adi=session.get("kullanici_adi")
                if session.get("kullanici_id")
                else None,
            ),
            404,
        )

    kendi_mi = session.get("kullanici_id") == hedef["id"]
    return _profil_sayfasi_hazirla(hedef, kendi_profili=kendi_mi)


@app.post("/profil/guncelle")
def profil_guncelle():
    kullanici_id = session.get("kullanici_id")
    if not kullanici_id:
        return redirect(url_for("giris"))

    kullanici = kullanici_id_ile_bul(kullanici_id)
    if kullanici is None:
        session.clear()
        return redirect(url_for("giris"))

    ad = request.form.get("ad", "").strip()
    biyografi = request.form.get("biyografi", "").strip()
    kapak_arkaplan_url = request.form.get("kapak_arkaplan_url", "").strip()

    eski_foto = kullanici["profil_foto"] or ""
    yeni_foto = eski_foto

    if request.form.get("foto_kaldir") == "1":
        yeni_foto = ""
    else:
        dosya = request.files.get("profil_foto")
        if dosya and dosya.filename:
            uzanti = os.path.splitext(dosya.filename)[1].lower()
            if uzanti not in IZINLI_FOTO_UZANTILARI:
                flash("Sadece PNG, JPG veya WEBP fotoğraf yükleyebilirsiniz.", "error")
                return redirect(url_for("profil"))

            os.makedirs(AVATAR_KLASORU, exist_ok=True)
            dosya_adi = f"avatar_{kullanici_id}_{uuid.uuid4().hex[:8]}{uzanti}"
            dosya.save(os.path.join(AVATAR_KLASORU, dosya_adi))
            yeni_foto = f"uploads/avatarlar/{dosya_adi}"

    basarili, mesaj = profil_guncelle_isle(
        kullanici_id, ad, biyografi, yeni_foto, kapak_arkaplan_url
    )
    if basarili:
        session["ad"] = ad
        if eski_foto and eski_foto != yeni_foto:
            eski_yol = os.path.join(app.static_folder, *eski_foto.split("/"))
            if os.path.isfile(eski_yol):
                os.remove(eski_yol)

    flash(mesaj, "success" if basarili else "error")
    return redirect(url_for("profil"))


@app.route("/sifremi-unuttum", methods=["GET", "POST"])
def sifremi_unuttum():
    if session.get("kullanici_id"):
        return redirect(url_for("ana_sayfa"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        basarili, mesaj, bilgi = sifre_sifirlama_talebi_olustur(email)

        if not basarili:
            flash(mesaj, "error")
            return render_template("sifremi_unuttum.html", email=email)

        if bilgi is not None:
            sifirlama_linki = url_for(
                "sifre_sifirla_token",
                token=bilgi["token"],
                _external=True,
            )
            mail_gonderildi, mail_hatasi = sifre_sifirlama_maili_gonder(
                bilgi["email"],
                bilgi["ad"],
                bilgi["kod"],
                sifirlama_linki,
            )
            if not mail_gonderildi:
                flash(mail_hatasi, "error")
                return render_template("sifremi_unuttum.html", email=email)

        session["sifirlama_email"] = email
        flash(mesaj, "success")
        return redirect(url_for("sifre_sifirla"))

    email = request.args.get("email", "").strip().lower() or session.get(
        "sifirlama_email", ""
    )
    return render_template("sifremi_unuttum.html", email=email)


@app.route("/sifre-sifirla", methods=["GET", "POST"])
def sifre_sifirla():
    if session.get("kullanici_id"):
        return redirect(url_for("ana_sayfa"))

    email = (
        request.form.get("email", "").strip().lower()
        or request.args.get("email", "").strip().lower()
        or session.get("sifirlama_email", "")
    )

    if request.method == "POST":
        kod = request.form.get("kod", "").strip()
        yeni_sifre = request.form.get("yeni_sifre", "")
        yeni_sifre_tekrar = request.form.get("yeni_sifre_tekrar", "")

        basarili, mesaj = sifre_sifirla_kod_ile(
            email, kod, yeni_sifre, yeni_sifre_tekrar
        )
        flash(mesaj, "success" if basarili else "error")

        if basarili:
            session.pop("sifirlama_email", None)
            return redirect(url_for("giris"))

        if email:
            session["sifirlama_email"] = email

    return render_template("sifre_sifirla.html", email=email, token=None)


@app.route("/sifre-sifirla/<token>", methods=["GET", "POST"])
def sifre_sifirla_token(token):
    if session.get("kullanici_id"):
        return redirect(url_for("ana_sayfa"))

    if request.method == "GET":
        gecerli, hata_mesaji, _ = sifre_sifirlama_token_gecerli_mi(token)
        if not gecerli:
            flash(hata_mesaji, "error")
            return redirect(url_for("sifremi_unuttum"))
        return render_template("sifre_sifirla.html", email="", token=token)

    yeni_sifre = request.form.get("yeni_sifre", "")
    yeni_sifre_tekrar = request.form.get("yeni_sifre_tekrar", "")
    basarili, mesaj = sifre_sifirla_token_ile(token, yeni_sifre, yeni_sifre_tekrar)
    flash(mesaj, "success" if basarili else "error")

    if basarili:
        session.pop("sifirlama_email", None)
        return redirect(url_for("giris"))

    gecerli, _, _ = sifre_sifirlama_token_gecerli_mi(token)
    if not gecerli:
        return redirect(url_for("sifremi_unuttum"))

    return render_template("sifre_sifirla.html", email="", token=token)


@app.get("/uyeler")
def uyeler():
    if not session.get("kullanici_id"):
        return redirect(url_for("giris"))

    uye_arama = request.args.get("ara", "").strip()
    uye_listesi = uyeleri_listele(uye_arama)
    return render_template(
        "uyeler.html",
        uyeler=uye_listesi,
        uye_arama=uye_arama,
        kullanici_adi=session.get("kullanici_adi"),
    )


if __name__ == "__main__":
    app.run(debug=True)
