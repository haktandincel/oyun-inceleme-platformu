import os
import time
from datetime import UTC, datetime, timedelta

import requests
from dotenv import load_dotenv

load_dotenv()
TOKEN_URL = "https://id.twitch.tv/oauth2/token"
API_URL = "https://api.igdb.com/v4"
_token = {"value": None, "expires_at": 0}

_cache = {}


def _get_cached(key):
    entry = _cache.get(key)
    if entry and time.time() < entry["expires_at"]:
        return entry["value"]
    return None


def _set_cached(key, value, ttl=600):
    _cache[key] = {"value": value, "expires_at": time.time() + ttl}


KATEGORILER = [
    {
        "slug": "populer",
        "ad": "Öne Çıkanlar",
        "aciklama": "Oyuncuların en çok puanladığı ve konuştuğu klasikler",
        "where": "total_rating >= 78 & total_rating_count >= 500",
        "default_sort": "total_rating_count desc",
    },
    {
        "slug": "rpg",
        "ad": "Rol Yapma (RPG)",
        "aciklama": "Derin dünyalar, karakter gelişimi ve unutulmaz hikayeler",
        "where": "genres = (12) & total_rating >= 75 & total_rating_count >= 150",
        "default_sort": "total_rating desc",
    },
    {
        "slug": "aksiyon",
        "ad": "Nişancı & Aksiyon",
        "aciklama": "Yüksek tempolu çatışmalar, nişancı ve yakın dövüş oyunları",
        "where": "genres = (5, 25) & total_rating >= 75 & total_rating_count >= 150",
        "default_sort": "total_rating_count desc",
    },
    {
        "slug": "macera",
        "ad": "Macera",
        "aciklama": "Keşif odaklı yolculuklar ve atmosferik deneyimler",
        "where": "genres = (31) & total_rating >= 75 & total_rating_count >= 150",
        "default_sort": "total_rating desc",
    },
    {
        "slug": "indie",
        "ad": "Bağımsız (Indie)",
        "aciklama": "Küçük ekiplerden çıkan özgün ve yaratıcı başyapıtlar",
        "where": "genres = (32) & total_rating >= 75 & total_rating_count >= 100",
        "default_sort": "total_rating desc",
    },
    {
        "slug": "strateji",
        "ad": "Strateji & Taktik",
        "aciklama": "Hamleni planla, kaynakları yönet ve zafere ulaş",
        "where": "genres = (15, 11, 16, 24) & total_rating >= 75 & total_rating_count >= 80",
        "default_sort": "total_rating desc",
    },
    {
        "slug": "bulmaca-platform",
        "ad": "Platform & Bulmaca",
        "aciklama": "Reflekslerini ve zekanı sınayan keyifli yapımlar",
        "where": "genres = (8, 9) & total_rating >= 75 & total_rating_count >= 100",
        "default_sort": "total_rating desc",
    },
    {
        "slug": "yaris-spor",
        "ad": "Yarış & Spor",
        "aciklama": "Hız tutkusu, pistler ve rekabetçi spor müsabakaları",
        "where": "genres = (10, 14) & genres != (5) & total_rating >= 72 & total_rating_count >= 50",
        "default_sort": "total_rating_count desc",
    },
]

_KATEGORI_MAP = {kat["slug"]: kat for kat in KATEGORILER}

_SIRALAMA_MAP = {
    "populer": "total_rating_count desc",
    "puan": "total_rating desc",
    "yeni": "first_release_date desc",
}

_CARD_FIELDS = (
    "name, summary, first_release_date, cover.image_id, "
    "genres.name, platforms.abbreviation, total_rating, total_rating_count"
)


_cache = {}


def _get_cached(key):
    item = _cache.get(key)
    if item and time.time() < item[1]:
        return item[0]
    _cache.pop(key, None)
    return None


def _set_cached(key, value, ttl=1800):
    _cache[key] = (value, time.time() + ttl)


def get_token():
    if _token["value"] and time.time() < _token["expires_at"] - 60:
        return _token["value"]
    r = requests.post(
        TOKEN_URL,
        params={
            "client_id": os.environ.get("IGDB_CLIENT_ID"),
            "client_secret": os.environ.get("IGDB_CLIENT_SECRET"),
            "grant_type": "client_credentials",
        },
        timeout=10,
    )

    print("Status:", r.status_code)
    print("Response:", r.text)

    r.raise_for_status()
    data = r.json()
    _token["value"] = data["access_token"]
    _token["expires_at"] = time.time() + data["expires_in"]
    return _token["value"]


def _timestamp_to_year(ts):
    if ts is None:
        return None
    try:
        dt = datetime(1970, 1, 1, tzinfo=UTC) + timedelta(seconds=int(ts))
        return dt.year
    except (ValueError, TypeError, OverflowError):
        return None


def _format_game(raw):
    cover_obj = raw.get("cover") or {}
    image_id = cover_obj.get("image_id")
    total_rating = raw.get("total_rating")

    star_score = (
        round(total_rating / 20, 1) if isinstance(total_rating, (int, float)) else None
    )
    percent_score = (
        round(total_rating) if isinstance(total_rating, (int, float)) else None
    )

    genres = [g["name"] for g in (raw.get("genres") or []) if g.get("name")]
    platforms = [
        p["abbreviation"] for p in (raw.get("platforms") or []) if p.get("abbreviation")
    ]

    return {
        "id": raw.get("id"),
        "name": raw.get("name", "İsimsiz Oyun"),
        "summary": raw.get("summary") or "",
        "year": _timestamp_to_year(raw.get("first_release_date")),
        "cover_url": cover_url(image_id, "cover_big") if image_id else None,
        "cover_url_2x": cover_url(image_id, "cover_big_2x") if image_id else None,
        "star_score": star_score,
        "percent_score": percent_score,
        "rating_count": raw.get("total_rating_count") or 0,
        "genres": genres,
        "platforms": platforms[:4],
    }


def _base_where():
    now_ts = int(time.time())
    return (
        "cover != null & version_parent = null & game_type = (0, 8, 9, 10) "
        f"& first_release_date != null & first_release_date <= {now_ts}"
    )


def query(endpoint, body):
    r = requests.post(
        f"{API_URL}/{endpoint}",
        data=body,
        headers={
            "Client-ID": os.environ.get("IGDB_CLIENT_ID"),
            "Authorization": f"Bearer {get_token()}",
        },
        timeout=10,
    )
    r.raise_for_status()
    return r.json()


def search_games(term, limit=10):
    term = term.replace('"', "")
    return query(
        "games",
        f'search "{term}"; '
        "fields name, summary, first_release_date, cover.image_id, genres.name; "
        f"limit {limit};",
    )


def get_category_meta(slug):
    return _KATEGORI_MAP.get(slug)


def cover_url(image_id, size="cover_big"):
    return f"https://images.igdb.com/igdb/image/upload/t_{size}/{image_id}.jpg"


def platform_logo_url(image_id, size="logo_med"):
    if not image_id:
        return None
    return f"https://images.igdb.com/igdb/image/upload/t_{size}/{image_id}.png"


def get_home_categories(limit_per_category=10):
    cache_key = f"home_categories:{limit_per_category}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    base = _base_where()
    blocks = []
    for kat in KATEGORILER:
        blocks.append(
            f'query games "{kat["slug"]}" {{\n'
            f"    fields {_CARD_FIELDS};\n"
            f"    where {base} & {kat['where']};\n"
            f"    sort {kat['default_sort']};\n"
            f"    limit {limit_per_category};\n"
            f"}};"
        )

    raw_results = query("multiquery", "\n".join(blocks))
    result_by_slug = {item["name"]: item.get("result", []) for item in raw_results}

    categories_with_games = []
    for kat in KATEGORILER:
        games = [_format_game(g) for g in result_by_slug.get(kat["slug"], [])]
        categories_with_games.append(
            {
                "slug": kat["slug"],
                "ad": kat["ad"],
                "aciklama": kat["aciklama"],
                "oyunlar": games,
            }
        )

    _set_cached(cache_key, categories_with_games)
    return categories_with_games


def get_category_games(slug, sort_by="populer", limit=24):
    kat = _KATEGORI_MAP.get(slug)
    if not kat:
        return None, []

    sort_clause = _SIRALAMA_MAP.get(sort_by, kat["default_sort"])
    cache_key = f"cat:{slug}:{sort_by}:{limit}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return kat, cached

    base = _base_where()
    body = (
        f"fields {_CARD_FIELDS}; "
        f"where {base} & {kat['where']}; "
        f"sort {sort_clause}; "
        f"limit {limit};"
    )
    raw_games = query("games", body)
    games = [_format_game(g) for g in raw_games]
    _set_cached(cache_key, games)
    return kat, games


def search_games_formatted(term, limit=24):
    term = (term or "").replace('"', "").strip()
    if not term:
        return []

    cache_key = f"search:{term.lower()}:{limit}"
    cached = _get_cached(cache_key)
    if cached is not None:
        return cached

    raw_games = search_games(term, limit=limit)
    games = [_format_game(g) for g in raw_games]
    _set_cached(cache_key, games, ttl=300)
    return games


_AYLAR = [
    "Ocak",
    "Şubat",
    "Mart",
    "Nisan",
    "Mayıs",
    "Haziran",
    "Temmuz",
    "Ağustos",
    "Eylül",
    "Ekim",
    "Kasım",
    "Aralık",
]

_DETAY_ALANLARI = (
    "name, summary, storyline, first_release_date, cover.image_id, "
    "genres.name, platforms.name, platforms.abbreviation, "
    "platforms.platform_logo.image_id, "
    "involved_companies.developer, involved_companies.publisher, "
    "involved_companies.company.name, screenshots.image_id, "
    "rating, rating_count, aggregated_rating, aggregated_rating_count, "
    "total_rating, total_rating_count"
)


def _tarihe_cevir(zaman_damgasi):
    if zaman_damgasi is None:
        return None
    try:
        tarih = datetime(1970, 1, 1, tzinfo=UTC) + timedelta(seconds=int(zaman_damgasi))
        return f"{tarih.day} {_AYLAR[tarih.month - 1]} {tarih.year}"
    except (ValueError, TypeError, OverflowError):
        return None


def _puanlari_hesapla(ham_puan):
    if not isinstance(ham_puan, (int, float)):
        return None, None
    return round(ham_puan / 20, 1), round(ham_puan)


def _oyun_detay_bicimlendir(ham):
    kapak_nesnesi = ham.get("cover") or {}
    kapak_id = kapak_nesnesi.get("image_id")

    yildiz_puan, yuzdelik_puan = _puanlari_hesapla(ham.get("total_rating"))
    kullanici_yildiz_puan, kullanici_yuzdelik_puan = _puanlari_hesapla(
        ham.get("rating")
    )
    _, elestirmen_puan = _puanlari_hesapla(ham.get("aggregated_rating"))

    turler = [t["name"] for t in (ham.get("genres") or []) if t.get("name")]

    platformlar = []
    gorulen_platformlar = set()
    for p in ham.get("platforms") or []:
        platform_adi = p.get("name") or p.get("abbreviation")
        if not platform_adi:
            continue

        pc_mi = (
            p.get("id") == 6
            or p.get("abbreviation") == "PC"
            or platform_adi == "PC (Microsoft Windows)"
        )
        gosterim_adi = "PC" if pc_mi else platform_adi

        if gosterim_adi not in gorulen_platformlar:
            gorulen_platformlar.add(gosterim_adi)
            logo_id = None if pc_mi else (p.get("platform_logo") or {}).get("image_id")
            platformlar.append(
                {
                    "ad": gosterim_adi,
                    "kisaltma": "PC"
                    if pc_mi
                    else (p.get("abbreviation") or platform_adi),
                    "logo_url": platform_logo_url(logo_id),
                }
            )

    gelistiriciler = []
    yayincilar = []
    for sirket_kaydi in ham.get("involved_companies") or []:
        sirket_adi = (sirket_kaydi.get("company") or {}).get("name")
        if not sirket_adi:
            continue
        if sirket_kaydi.get("developer") and sirket_adi not in gelistiriciler:
            gelistiriciler.append(sirket_adi)
        if sirket_kaydi.get("publisher") and sirket_adi not in yayincilar:
            yayincilar.append(sirket_adi)

    ekran_goruntuleri = []
    for g in ham.get("screenshots") or []:
        gorsel_id = g.get("image_id")
        if gorsel_id:
            ekran_goruntuleri.append(
                {
                    "kucuk": cover_url(gorsel_id, "screenshot_big"),
                    "tam": cover_url(gorsel_id, "1080p"),
                }
            )

    return {
        "id": ham.get("id"),
        "ad": ham.get("name", "İsimsiz Oyun"),
        "ozet": ham.get("summary") or "",
        "hikaye": ham.get("storyline") or "",
        "yil": _timestamp_to_year(ham.get("first_release_date")),
        "cikis_tarihi": _tarihe_cevir(ham.get("first_release_date")),
        "kapak_url": cover_url(kapak_id, "cover_big_2x") if kapak_id else None,
        "arkaplan_url": ekran_goruntuleri[0]["tam"] if ekran_goruntuleri else None,
        "turler": turler,
        "platformlar": platformlar,
        "gelistiriciler": gelistiriciler,
        "yayincilar": yayincilar,
        "ekran_goruntuleri": ekran_goruntuleri,
        "yildiz_puan": yildiz_puan,
        "yuzdelik_puan": yuzdelik_puan,
        "oy_sayisi": ham.get("total_rating_count") or 0,
        "kullanici_yildiz_puan": kullanici_yildiz_puan,
        "kullanici_yuzdelik_puan": kullanici_yuzdelik_puan,
        "kullanici_oy_sayisi": ham.get("rating_count") or 0,
        "elestirmen_puan": elestirmen_puan,
        "elestirmen_oy_sayisi": ham.get("aggregated_rating_count") or 0,
    }


def oyun_detay_getir(oyun_id):
    onbellek_anahtari = f"oyun_detay:{oyun_id}"
    onbellekten = _get_cached(onbellek_anahtari)
    if onbellekten is not None:
        return onbellekten

    sorgu = f"fields {_DETAY_ALANLARI}; where id = {int(oyun_id)}; limit 1;"
    ham_oyunlar = query("games", sorgu)
    if not ham_oyunlar:
        return None

    detay = _oyun_detay_bicimlendir(ham_oyunlar[0])
    _set_cached(onbellek_anahtari, detay, ttl=1800)
    return detay
