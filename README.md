# SmartShop AI v3 — AI shopping recommender for **millions of products**

v2 had 57 hand-typed products. v3 ships a **catalog generator (1M+ products, each with an image URL)**,
a **CSV importer for real datasets**, and a re-engineered search + recommendation stack that stays fast at that size.

| | v2 | v3 |
|---|---|---|
| Catalog | 57 products | **1,000,000+ generated** (`--count` up to your disk), or import your own CSV |
| Images | empty | every product has an `image` URL (configurable template / real URLs from CSV) |
| Search | `LIKE '%word%'` full scans | **SQLite FTS5** (prefix, stemming, BM25) + b-tree indexes |
| API lists | whole table | **paginated** (`limit/offset`, `has_more`), infinite scroll in the UI |
| Recommender | TF-IDF over *all* products per request | **2-stage**: indexed candidate generation → hybrid ranking of a few hundred items |
| Cross-sell / upsell | top of recs | **taxonomy complements** (phone → case, charger…) and **same-type, pricier, well-rated** |
| Facets | none | subcategory chips, in-stock, price, sort, search-as-you-type |

## Measured on this build (1,000,000 products, 3,000 users, 87k events, 1 CPU core / 4 GB RAM)

| Step | Result |
|---|---|
| Generate + insert 1M products | ~18 s (≈55k rows/s) |
| Build indexes + full-text index | ~33 s |
| **Total `python -m app.seed`** | **~53 s**, database file ≈ **680 MB** |
| Browse / category / filters / pagination | 3–13 ms |
| Full-text search (specific: "wireless mouse", "python book") | 12–31 ms |
| Full-text search (very broad: "phone", "black") | ~80 ms |
| Recommendations / cross-sell / upsell | 27–100 ms / ~5 ms / ~5 ms |
| Cold-start user | ~8 ms |

(Warm cache, `fastapi.testclient`, best of 2. First hit after a restart reads from disk and is slower. Timings on your machine will differ.)
`pytest` runs 9 end-to-end tests (search, pagination, injection safety, recommendations, real-time learning, chatbot, checkout). The React build compiles cleanly.

## Quick start

```bash
# 1) backend
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                                      # optional
python -m app.seed                                        # 1,000,000 products (~1 min)
#   python -m app.seed --count 100000     quick demo
#   python -m app.seed --count 5000000    bigger (see "Scaling" below)
uvicorn app.main:app --port 8000

# 2) frontend (second terminal)
cd frontend
npm install
npm run dev                                               # http://localhost:5173
```

Upgrading from v2: delete `backend/smartshop.db` first (schema changed), or run `python -m app.seed --reset`.
API docs: http://localhost:8000/docs · Tests: `pip install -r requirements-dev.txt && pytest -q`

## Product images

Every product now shows a picture, with three layers (tried in this order by `Img` in `frontend/src/App.jsx`):

1. **Real photo URL** - used when the product has one (e.g. imported from a CSV, see below).
2. **Generated image** - `GET /api/products/{id}/image.svg` (`backend/app/images.py`). A clean 400x400 picture with an icon specific to the
   product type (all 153 types), category colours and the brand name. Needs no internet, no storage and no seeding step, so it works for
   every one of the 1M+ products and for products already in your database.
3. **Emoji tile** - last resort if even the API image can't load.

The old default placeholder host (`loremflickr.com`) is ignored in the default `auto` mode: it was often unreachable and returned random
photos that did not match the product. Control this with `VITE_IMAGE_MODE` in `frontend/.env`:

| Value | Behaviour |
|---|---|
| `auto` (default) | real URLs first, but skip loremflickr placeholders -> generated image |
| `remote` | always try the stored `image` URL first (use if you point `IMAGE_URL_TEMPLATE` at your own CDN/S3) |
| `generated` | never use stored URLs, always the generated image |

Generated images are illustrations, not photographs. For real product photos, import a dataset that has image URLs (next section).

## Real product photos (new)

Generated pictures are illustrations. To show **real photos**, the app now has a photo layer (tried in this order by `Img` in `frontend/src/App.jsx`):

1. the product's own `image` URL (real URLs from an imported CSV),
2. **a real photo of the product type** - `GET /api/photos/{slug}` serves `backend/static/product_photos/<slug>.jpg|png|webp` (e.g. `smartwatch.jpg`, `running-shoes.jpg`),
3. the generated illustration, then the emoji tile.

Fill the folder automatically (needs internet; standard library only):

```bash
cd backend
python tools/fetch_product_photos.py                          # Wikimedia Commons, no key
PEXELS_API_KEY=your_key python tools/fetch_product_photos.py  # Pexels (free key) - usually nicer photos
python tools/fetch_product_photos.py --only smartwatch laptop # a few types
```
Windows PowerShell: `$env:PEXELS_API_KEY="your_key"; python tools/fetch_product_photos.py`

It saves one photo per product type (153 types, so every one of the 1M+ products gets a matching real photo) plus `credits.csv` with the author and licence of each photo - cite these in your report. You can overwrite any file with your own `<slug>.jpg`. Types without a file simply keep the generated image.

## Using REAL products (recommended for a final submission)

```bash
python -m app.import_csv your_products.csv                    # keep the dataset's categories
python -m app.import_csv your_products.csv --map-to-default   # fold them into the 12 built-in categories
python -m app.import_csv huge.csv.gz --limit 2000000 --replace
```
Columns are auto-detected (name/title, price/discounted_price, actual_price/mrp, category (trees like `A|B|C` are split), brand,
rating, rating_count, description/about_product, img_link/image_url…). Prices such as `₹1,099` are cleaned, the first image URL in a cell is used,
rows without a name or price are skipped. Tested with an Amazon-style CSV. Public product CSVs (for example Amazon/Flipkart datasets on Kaggle) work this way — check each dataset's licence before using it.

## How the AI scales

**Stage 1 — candidate generation** (`recommender.py`, indexed SQL, a few hundred items):
best sellers in your favourite product types and brands · sibling types + trending in favourite categories · collaborative filtering
(users who share your products → what else they liked) · full-text matches for your recent searches.

**Stage 2 — ranking** (in memory, only those candidates):

| Signal | Weight |
|---|---|
| Content similarity (TF-IDF cosine vs. your weighted history) | 0.40 |
| Collaborative filtering | 0.25 |
| Real-time behaviour (your last 10 events) | 0.20 |
| Brand / category / price-fit affinity | 0.10 |
| Popularity (Bayesian rating × log reviews) | 0.05 |

Extras: 14-day recency decay · event weights (view 1, search 1.5, cart 3, rating 4, purchase 5) · durable goods you just bought are down-weighted
(groceries/beauty/health can repeat) · diversity cap per product type · cold start uses profile preferences + best sellers · new events affect the very next request.

## Project structure

```
backend/app/
  main.py          API (paginated products, facets, suggest, recs, chat, events, checkout, orders)
  search.py        indexes, FTS5, paginated search, cached facets, suggestions
  recommender.py   two-stage hybrid recommender
  chatbot.py       intent/entity shopping assistant on top of search + recommender
  taxonomy.py      12 categories, 153 product types, fictional brands, complements
  generator.py     fast deterministic catalog generator (image URLs included)
  seed.py          one-command DB build (products → indexes → users/events)
  import_csv.py    load real datasets
  payments.py      simulated gateway (card/UPI/netbanking/COD)
backend/tests/     pytest smoke tests
frontend/src/      React UI (infinite scroll, subcategory chips, discount badges, cart, checkout, chat)
docs/SCALING.md    design notes, limits, PostgreSQL path
```

## Scaling notes and honest limits

* Brand names are **fictional**; descriptions/ratings/reviews/prices are synthetic. The catalog is for load-testing and demos, not real commerce data.
* SQLite handles 1M comfortably. 5M products is roughly 5× the disk (~3–4 GB) and seed time, and broad searches grow roughly linearly (extrapolated, not measured) — at that point move to PostgreSQL/Elasticsearch/OpenSearch (see `docs/SCALING.md`).
* Offsets are capped at 10,000; use narrower filters/search beyond that.
* The payment module is a **simulation** (demo card `4242 4242 4242 4242`; ending `0002` declines). Plug in Razorpay/Stripe for real money.
* Demo login is a fixed user (id 1) in `frontend/src/App.jsx` (`USER`); there is no real authentication.
