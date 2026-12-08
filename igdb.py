import os, time , requests

TOKEN_URL = "https://id.twitch.tv/oauth2/token"
API_URL = "https://api.igdb.com/v4"
_token = {"value": None, "expires_at": 0}

def get_token():
    if _token["value"] and time.time() < _token["expires_at"] - 60:
        return _token["value"]
    r = requests.post(TOKEN_URL, params={
        "client_id": os.environ.get("IGDB_CLIENT_ID"),
        "client_secret": os.environ.get("IGDB_CLIENT_SECRET"),
        "grant_type": "client_credentials"
    }, timeout = 10)

    print("Status:", r.status_code)
    print("Response:", r.text)

    r.raise_for_status()
    data = r.json()
    _token["value"] = data["access_token"]
    _token["expires_at"] = time.time() + data["expires_in"]
    return _token["value"]

def query(endpoint, body):
    r = requests.post(f"{API_URL}/{endpoint}", data=body,headers={
    "Client-ID": os.environ.get("IGDB_CLIENT_ID"),
    "Authorization": f"Bearer {get_token()}",
    },timeout = 10)
    r.raise_for_status()
    return r.json()

def search_games(term, limit=10):
    term = term.replace('"',"")
    return query("games", f'search "{term}"; '
        "fields name, summary, first_release_date, cover.image_id, genres.name; "
        f"limit {limit};")

def cover_url(image_id, size="cover_big"):
    return f"https://images.igdb.com/igdb/image/upload/t_{size}/{image_id}.jpg"                  