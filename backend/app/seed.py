"""One-stop database seeding.

    python -m app.seed                      # 1,000,000 products + demo users/events
    python -m app.seed --count 5000000      # bigger catalog (needs ~4-5 GB disk)
    python -m app.seed --count 50000        # quick demo
    python -m app.seed --reset              # wipe and rebuild

Steps: create tables -> bulk insert products (no indexes) -> build indexes + full-text index
-> synthetic users/behaviour events (so collaborative filtering has signal) -> demo users.
"""
import argparse
import random
import time
from datetime import datetime, timedelta

from sqlalchemy import text

from . import models  # noqa: F401  (registers tables)
from . import search
from .database import Base, engine, DATABASE_URL, utcnow
from .generator import bulk_insert_products

FIRST = ["Aarav", "Diya", "Kavin", "Meera", "Rohan", "Ananya", "Vikram", "Sana", "Arjun", "Priya", "Karthik", "Nisha",
         "Rahul", "Divya", "Siddharth", "Pooja", "Imran", "Lakshmi", "Dev", "Tara"]
LAST = ["Iyer", "Rao", "Nair", "Khan", "Reddy", "Menon", "Sharma", "Das", "Patel", "Singh", "Kumar", "Joseph"]
EVENT_MIX = [("view", 0.62), ("cart", 0.17), ("purchase", 0.09), ("rating", 0.12)]

DEMO_USERS = [
    (1, "Swathi", "swathi@example.com", "technology, fitness, productivity"),
    (2, "Lavannyaa", "lavannyaa@example.com", "fashion, beauty"),
    (3, "Lavanya", "lavanya@example.com", "home, books"),
]
# (user_id, subcategory, event_type, value, days_ago)
DEMO_EVENTS = [
    (1, "Smartwatch", "view", 1, 1), (1, "Headphones", "cart", 1, 2), (1, "Wireless Mouse", "purchase", 1, 5),
    (1, "Programming Book", "rating", 5, 6),
    (2, "Jacket", "purchase", 1, 2), (2, "Face Serum", "view", 1, 1),
    (3, "Desk Lamp", "purchase", 1, 4), (3, "Office Chair", "view", 1, 1),
]


def _ts(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S.%f")


def bulk_begin(engine):
    with engine.begin() as c:
        search.drop_triggers(c)


def bulk_finish(engine, log=print):
    """Indexes + FTS + planner stats. Run once after loading products."""
    t = time.time()
    with engine.begin() as c:
        log("  creating b-tree indexes...")
        search.ensure_indexes(c)
        if search.fts_supported(c):
            search.create_fts(c, rebuild=True, log=log)
            search.create_triggers(c)
        else:
            log("  ! this SQLite build has no FTS5 - search falls back to slower LIKE matching")
        log("  analyzing tables...")
        c.execute(text("ANALYZE"))
    log(f"  indexing finished in {time.time() - t:.0f}s")


def seed_synthetic_users(engine, n_users, events_per_user, seed=7, log=print):
    """Thousands of users with category-focused behaviour, concentrated on popular items
    (power-law) so users overlap - this is what lets collaborative filtering work."""
    if n_users <= 0:
        return
    rng = random.Random(seed)
    with engine.connect() as c:
        cats = [r[0] for r in c.execute(text("SELECT category FROM products GROUP BY category")).all()]
        pools = {}
        for cat in cats:
            pools[cat] = [r[0] for r in c.execute(text(
                "SELECT id FROM products WHERE category=:c AND stock>0 ORDER BY popularity DESC LIMIT 4000"), {"c": cat})]
        start = (c.execute(text("SELECT COALESCE(MAX(id),0) FROM users")).scalar() or 0) + 1
    users, events, now = [], [], utcnow()
    types, weights = zip(*EVENT_MIX)
    for i in range(n_users):
        uid = start + i
        prefs = rng.sample(cats, k=min(len(cats), rng.choice([1, 2, 2, 3])))
        users.append((uid, f"{rng.choice(FIRST)} {rng.choice(LAST)}", f"user{uid}@example.com", ", ".join(prefs)))
        for _ in range(max(5, int(rng.gauss(events_per_user, events_per_user / 3)))):
            pool = pools[rng.choice(prefs)]
            if not pool:
                continue
            pid = pool[int(len(pool) * rng.random() ** 3)]
            et = rng.choices(types, weights)[0]
            val = float(rng.randint(3, 5)) if et == "rating" else float(rng.randint(1, 2)) if et == "purchase" else 1.0
            events.append((uid, pid, et, val, "", _ts(now - timedelta(days=45 * rng.random() ** 2))))
    raw = engine.raw_connection()
    try:
        con = raw.driver_connection
        con.executemany("INSERT OR IGNORE INTO users (id,name,email,preferences) VALUES (?,?,?,?)", users)
        for k in range(0, len(events), 50_000):
            con.executemany("INSERT INTO events (user_id,product_id,event_type,value,query,created_at) VALUES (?,?,?,?,?,?)",
                            events[k:k + 50_000])
        con.commit()
    finally:
        raw.close()
    log(f"  synthetic users: {len(users):,}   behaviour events: {len(events):,}")


def seed_demo_users(engine, log=print):
    now = utcnow()
    with engine.begin() as c:
        for uid, name, email, prefs in DEMO_USERS:
            c.execute(text("INSERT OR IGNORE INTO users (id,name,email,preferences) VALUES (:i,:n,:e,:p)"),
                      {"i": uid, "n": name, "e": email, "p": prefs})
        c.execute(text("DELETE FROM events WHERE user_id IN (1,2,3)"))
        for uid, sub, et, val, days in DEMO_EVENTS:
            pid = c.execute(text("SELECT id FROM products WHERE subcategory=:s AND stock>0 "
                                 "ORDER BY popularity DESC LIMIT 1"), {"s": sub}).scalar()
            if pid:
                c.execute(text("INSERT INTO events (user_id,product_id,event_type,value,query,created_at) "
                               "VALUES (:u,:p,:t,:v,'',:d)"),
                          {"u": uid, "p": pid, "t": et, "v": float(val), "d": _ts(now - timedelta(days=days))})
    log("  demo users 1-3 ready (Swathi, Lavannyaa, Lavanya)")


def main():
    ap = argparse.ArgumentParser(description="Seed SmartShop AI with a large synthetic catalog")
    ap.add_argument("--count", type=int, default=1_000_000, help="number of products to generate (default 1,000,000)")
    ap.add_argument("--users", type=int, default=2000, help="synthetic users with behaviour history")
    ap.add_argument("--events-per-user", type=int, default=30)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--image-template", default=None,
                    help="image URL pattern with {id} {keyword} {category} {subcategory} (or env IMAGE_URL_TEMPLATE)")
    ap.add_argument("--reset", action="store_true", help="drop all tables first")
    args = ap.parse_args()

    t0 = time.time()
    print(f"Database: {DATABASE_URL}")
    if args.reset:
        print("Dropping existing tables...")
        with engine.begin() as c:
            for t in ("products_fts",):
                c.execute(text(f"DROP TABLE IF EXISTS {t}"))
        search.reset_fts_state()
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with engine.connect() as c:
        existing = c.execute(text("SELECT COUNT(*) FROM products")).scalar()
    if existing and not args.reset:
        print(f"products table already has {existing:,} rows - adding {args.count:,} more "
              f"(use --reset to start over).")

    print(f"Generating {args.count:,} products...")
    bulk_begin(engine)
    bulk_insert_products(engine, args.count, args.image_template, args.seed)
    print("Building indexes...")
    bulk_finish(engine)
    print("Creating users and behaviour data...")
    seed_synthetic_users(engine, args.users, args.events_per_user)
    seed_demo_users(engine)
    print(f"\nDone in {time.time() - t0:.0f}s. Start the API:  uvicorn app.main:app --port 8000")


if __name__ == "__main__":
    main()
