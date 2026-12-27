import requests
from flask import Flask, flash, redirect, render_template, request, session, url_for

from db import tablo_olustur
from igdb import (
    KATEGORILER,
    get_category_games,
    get_home_categories,
    oyun_detay_getir,
    search_games_formatted,
)
from logic import giris_isle, kayit_isle

app = Flask(__name__)
app.json.ensure_ascii = False
app.secret_key = "oyun-platformu-gizli-anahtar"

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

    return (
        render_template(
            "oyun_detay.html",
            oyun=oyun,
            hata_mesaji=hata_mesaji,
            kullanici_adi=session.get("kullanici_adi")
            if session.get("kullanici_id")
            else None,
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
        email = request.form.get("email", "").strip()
        sifre = request.form.get("sifre", "")
        sifre_tekrar = request.form.get("sifre_tekrar", "")

        basarili, mesaj = kayit_isle(ad, kullanici_adi, email, sifre, sifre_tekrar)

        flash(mesaj, "success" if basarili else "error")

        if basarili:
            return redirect(url_for("giris"))  # Kayıt sonrası giriş sayfasına yönlendir
    return render_template("kayit.html")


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

    return render_template("giris.html")


@app.route("/cikis")
def cikis():
    session.clear()
    flash("Çıkış yapıldı.", "success")
    return redirect(url_for("giris"))


if __name__ == "__main__":
    app.run(debug=True)
