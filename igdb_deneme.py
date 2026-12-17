from dotenv import load_dotenv

load_dotenv()

import igdb

token = igdb.get_token()
print(f"Token: {token}")

sonuclar = igdb.search_games("The Witcher 3", limit=5)
for oyun in sonuclar:
    kapak = oyun.get("cover", {}).get("image_id")
    print(
        f"Oyun: {oyun.get('name')}, Kapak: {kapak}, Kapak URL: {igdb.cover_url(kapak) if kapak else 'Yok'}"
    )
