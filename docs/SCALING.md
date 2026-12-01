# Scaling notes

## What changed vs v2 and why
| Problem at 1M rows | v3 fix |
|---|---|
| `SELECT * FROM products` on every request | pagination (`limit`≤60, `offset`≤10,000), `has_more` via limit+1 (no `COUNT(*)`) |
| `ILIKE '%word%'` on name/description/tags | FTS5 virtual table over name, brand, subcategory, tags, category (porter stemming, prefix search, BM25) |
| TF-IDF fit on the whole catalog per request | fit on ~300–800 candidates + the user's seed products only |
| Python loop over all events for collaborative filtering | indexed SQL on `events(product_id)` / `events(user_id, created_at)` → 60 nearest users |
| Slow bulk load (index maintenance per row) | indexes + FTS built **after** bulk insert; triggers keep FTS in sync afterwards |
| Category counts via table scan on every page view | one `GROUP BY` over a covering index, cached for 10 min |
| Lost update on stock | atomic `UPDATE … WHERE stock >= :qty` |

## Indexes (created by `search.ensure_indexes`)
`(category, subcategory)`, `(category, popularity DESC)`, `(subcategory, popularity DESC)`, `(category, price)`,
`(category, rating DESC)`, `(popularity DESC)`, `(price)`, `(rating DESC, reviews DESC)`, `events(user_id, created_at)`, `events(product_id)`, `orders(user_id)`.

## When SQLite stops being enough
* Concurrent writers / multiple API servers → **PostgreSQL**. Use `DATABASE_URL=postgresql+psycopg://…`; the API falls back to `LIKE` matching until you add a
  `tsvector` + GIN index (or `pg_trgm`) and swap the `MATCH` branch in `search.search_products`. `app.seed` (bulk generator) is SQLite-only;
  generate there and load into Postgres with `COPY`, or use `app.import_csv` style loading.
* 10M+ products or typo tolerance/facets → **Elasticsearch/OpenSearch** for search, keep SQL for orders.
* Heavy personalization → precompute user/item embeddings offline (e.g. ALS or two-tower) and serve candidates from a vector index (FAISS/pgvector); keep the ranking stage as is.
* Put images on a CDN and store only the URL (already the design).
* Add Redis for the 10-minute facet/trending caches if you run several API workers (currently an in-process cache).
