from flask import Flask, render_template, request, redirect, url_for, flash, session

from db import tablo_olustur
from logic import kayit_isle, giris_isle

app = Flask(__name__)
app.json.ensure_ascii = False
app.secret_key = "oyun-platformu-gizli-anahtar"

tablo_olustur()


@app.get("/")
def ana_sayfa():
    if "ad" in session:
        return f"Oyun İnceleme Platformuna Hoş Geldin, {session['ad']}!"
    return "Oyun İnceleme Platformuna Hoş Geldiniz!"


@app.route("/kayit", methods=["GET", "POST"])
def kayit():
    if request.method == "POST":
        ad = request.form.get("ad", "").strip()
        kullanici_adi = request.form.get("kullanici_adi", "").strip()
        email = request.form.get("email", "").strip()
        sifre = request.form.get("sifre", "")
        sifre_tekrar = request.form.get("sifre_tekrar", "")

        basarili, mesaj = kayit_isle(
            ad,
            kullanici_adi,
            email,
            sifre,
            sifre_tekrar
        )

        flash(mesaj, "success" if basarili else "error")

        if basarili:
            return redirect(url_for("giris"))  # Kayıt sonrası giriş sayfasına yönlendir

    return render_template("kayit.html")


@app.route("/giris", methods=["GET", "POST"])
def giris():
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


if __name__ == "__main__":
    app.run(debug=True)