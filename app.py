
from flask import Flask, render_template, request, redirect, url_for, flash

from db import tablo_olustur
from logic import kayit_isle

app = Flask(__name__)
app.json.ensure_ascii = False

app.secret_key = "oyun-platformu-gizli-anahtar"

# Veritabanını ve tabloları oluştur
tablo_olustur()


@app.get("/")
def ana_sayfa():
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
            return redirect(url_for("kayit"))

    return render_template("kayit.html")


if __name__ == "__main__":
    app.run(debug=True)
