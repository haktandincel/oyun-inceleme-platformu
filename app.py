
from flask import Flask, render_template, request

app = Flask(__name__)
app.json.ensure_ascii = False

@app.get("/")
def ana_sayfa():
    return "Oyun İnceleme Platformuna Hoş Geldiniz!"

@app.get("/kayit")
def kayit():
    return render_template("kayit.html")

if __name__ == "__main__":
    app.run(debug=True)
