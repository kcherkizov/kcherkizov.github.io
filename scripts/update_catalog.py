import os, json, datetime, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError

key = os.environ.get("KINOPOISK_API_KEY")
if not key:
    raise SystemExit("Missing KINOPOISK_API_KEY")
path = Path("catalog.json")
old = json.loads(path.read_text(encoding="utf-8"))
items = {str(x["id"]): x for x in old["items"]}
today = datetime.date.today()
# Separate year bands to work within endpoint pagination limits.
bands = [(1900, 1979), (1980, 1989), (1990, 1999)] + [(y, y) for y in range(2000, today.year + 1)]
tasks = [(kind, start, end) for start, end in reversed(bands) for kind in ("FILM", "TV_SERIES")]
cursor = int(old.get("expansionCursor", 0)) % len(tasks)
selected = (tasks + tasks)[cursor:cursor + 4] if len(items) < 5000 else []
quota_hit = False
for kind, start, end in selected:
    if quota_hit or len(items) >= 5000:
        break
    if True:
        for page in range(1, 6):
            query = urlencode(dict(type=kind, order="NUM_VOTE", yearFrom=start, yearTo=end, page=page))
            req = Request("https://kinopoiskapiunofficial.tech/api/v2.2/films?" + query, headers={"X-API-KEY": key, "Accept": "application/json"})
            try:
                with urlopen(req, timeout=30) as response:
                    data = json.load(response)
            except HTTPError as exc:
                if exc.code in (402, 429):
                    quota_hit = True
                    print("API quota reached; saving progress")
                    break
                raise
            for x in data.get("items", []):
                title = x.get("nameRu") or x.get("nameOriginal") or x.get("nameEn")
                if not title or not x.get("kinopoiskId"):
                    continue
                id = x["kinopoiskId"]
                items[str(id)] = {**items.get(str(id), {}), **dict(id=id, title=title, type="movie" if kind=="FILM" else "tv", year=x.get("year"), genre=(x.get("genres") or [{}])[0].get("genre", "Другое"), rating=x.get("ratingKinopoisk"), poster=x.get("posterUrlPreview") or x.get("posterUrl") or "")}
            if len(items) >= 5000 or page >= data.get("totalPages", 1):
                break
            time.sleep(0.2)
    if not quota_hit:
        cursor = (cursor + 1) % len(tasks)
old["expansionCursor"] = cursor
# Enrich a small rotating batch to limit API consumption.
pending = [x for x in items.values() if not x.get("detailsChecked")]
for x in pending[:0 if quota_hit else 20]:
    try:
        req = Request("https://kinopoiskapiunofficial.tech/api/v2.2/films/" + str(x["id"]), headers={"X-API-KEY": key, "Accept": "application/json"})
        with urlopen(req, timeout=20) as response:
            detail = json.load(response)
        x["description"] = detail.get("description") or detail.get("shortDescription") or ""
        x["duration"] = detail.get("filmLength")
        x["countries"] = [c.get("country") for c in detail.get("countries", []) if c.get("country")]
        x["detailsChecked"] = True
    except Exception:
        break
# Fetch cast and video references in bounded batches.
def fetch_json(endpoint):
    req = Request("https://kinopoiskapiunofficial.tech" + endpoint, headers={"X-API-KEY": key, "Accept": "application/json"})
    with urlopen(req, timeout=20) as response:
        return json.load(response)

for x in [v for v in items.values() if not v.get("castChecked")][:0 if quota_hit else 10]:
    try:
        staff = fetch_json("/api/v1/staff?filmId=" + str(x["id"]))
        x["cast"] = [p.get("nameRu") or p.get("nameEn") for p in staff if p.get("professionKey") == "ACTOR" and (p.get("nameRu") or p.get("nameEn"))][:12]
        x["directors"] = [p.get("nameRu") or p.get("nameEn") for p in staff if p.get("professionKey") == "DIRECTOR" and (p.get("nameRu") or p.get("nameEn"))][:5]
        x["castChecked"] = True
    except Exception:
        break
for x in [v for v in items.values() if not v.get("videosChecked")][:0 if quota_hit else 10]:
    try:
        videos = fetch_json("/api/v2.2/films/" + str(x["id"]) + "/videos")
        x["videos"] = [{"name": v.get("name") or "Видео", "url": v["url"]} for v in videos.get("items", []) if v.get("site") == "YOUTUBE" and v.get("url")][:5]
        x["videosChecked"] = True
    except Exception:
        break
old.update(items=list(items.values()), updated=datetime.datetime.now(datetime.timezone.utc).isoformat())
path.write_text(json.dumps(old, ensure_ascii=False, indent=2), encoding="utf-8")
print("Catalog entries:", len(items))
