"""Download a real photo for every product TYPE (153 types) into backend/static/product_photos/.

Run from the backend folder, on a machine with internet access:

    python tools/fetch_product_photos.py                       # Wikimedia Commons (no key needed)
    PEXELS_API_KEY=xxxx python tools/fetch_product_photos.py   # Pexels (free key, nicer product photos)
    python tools/fetch_product_photos.py --only smartwatch laptop   # just some types
    python tools/fetch_product_photos.py --force                    # re-download existing files

Windows PowerShell:  $env:PEXELS_API_KEY="xxxx"; python tools/fetch_product_photos.py

Standard library only. Existing files are skipped, so you can re-run it safely. Check results
in the folder and replace any photo you don't like with your own <slug>.jpg.
A credits.csv (type, source, author, page, licence) is written next to the photos - keep it
and mention the sources in your report, because each photo has its own licence/attribution terms.
"""
import argparse, csv, json, os, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.taxonomy import TYPES  # noqa: E402

OUT = Path(os.getenv("PRODUCT_PHOTO_DIR") or Path(__file__).resolve().parent.parent / "static" / "product_photos")
UA = {"User-Agent": "SmartShopAI-student-project/1.0 (educational; contact: project owner)"}


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def get(url, headers=None, binary=False):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return data if binary else json.loads(data)


def pexels(term, key):
    d = get("https://api.pexels.com/v1/search?" + urllib.parse.urlencode({"query": term, "per_page": 1, "orientation": "square"}),
            {"Authorization": key})
    if not d.get("photos"):
        return None
    p = d["photos"][0]
    return dict(url=p["src"]["medium"], source="Pexels", author=p.get("photographer", ""), page=p["url"], licence="Pexels License")


def commons(term):
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 8,
        "gsrsearch": f"{term} filetype:bitmap", "prop": "imageinfo", "iiprop": "url|extmetadata|mime",
        "iiurlwidth": 500})
    d = get("https://commons.wikimedia.org/w/api.php?" + q)
    for page in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        ii = (page.get("imageinfo") or [{}])[0]
        if ii.get("mime") in ("image/jpeg", "image/png") and ii.get("thumburl"):
            m = ii.get("extmetadata", {})
            val = lambda k: re.sub("<[^>]+>", "", m.get(k, {}).get("value", ""))
            return dict(url=ii["thumburl"], source="Wikimedia Commons", author=val("Artist"),
                        page=ii.get("descriptionurl", ""), licence=val("LicenseShortName"))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="slugs or type names to fetch")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    key = os.getenv("PEXELS_API_KEY", "").strip()
    OUT.mkdir(parents=True, exist_ok=True)
    only = {slug(x) for x in a.only} if a.only else None
    credits_path = OUT / "credits.csv"
    credits = {}
    if credits_path.exists():
        credits = {r["slug"]: r for r in csv.DictReader(open(credits_path, encoding="utf-8"))}
    types = [t[0] for cat in TYPES.values() for t in cat]
    ok = miss = 0
    for name in types:
        sl = slug(name)
        if only and sl not in only:
            continue
        if not a.force and any((OUT / f"{sl}{e}").exists() for e in (".jpg", ".png", ".webp")):
            continue
        term = name
        try:
            hit = (pexels(term, key) if key else None) or commons(term + " product")  or commons(term)
            if not hit:
                raise RuntimeError("no result")
            data = get(hit["url"], binary=True)
            ext = ".png" if hit["url"].lower().split("?")[0].endswith(".png") else ".jpg"
            (OUT / f"{sl}{ext}").write_bytes(data)
            credits[sl] = dict(slug=sl, type=name, **{k: hit[k] for k in ("source", "author", "page", "licence")})
            ok += 1
            print(f"OK    {name:28s} <- {hit['source']}")
        except Exception as e:
            miss += 1
            print(f"MISS  {name:28s} ({e}) - add {sl}.jpg yourself or the generated image is used")
        time.sleep(0.6)  # be polite to the APIs
    with open(credits_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["slug", "type", "source", "author", "page", "licence"])
        w.writeheader(); w.writerows(credits.values())
    print(f"\nDone: {ok} downloaded, {miss} missing. Photos are in {OUT}")


if __name__ == "__main__":
    main()
