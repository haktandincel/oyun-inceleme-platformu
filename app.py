from flask import Flask

app = Flask(__name__)
app.json.ensure_ascii = False

@app.get("/")
def ana_sayfa():
    return "Merhaba, Flask uygulamasına hoş geldiniz!"


if __name__ == "__main__":
    app.run(debug=True)