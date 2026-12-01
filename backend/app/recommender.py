"""Hybrid recommender built for catalogs with millions of products.

v2 loaded EVERY product and re-fit TF-IDF on each request: O(catalog) per call.
v3 uses the two-stage design used by production recommenders:

  1. CANDIDATE GENERATION  (indexed SQL, a few hundred items, milliseconds)
       - best sellers in the user's favourite sub-categories / brands
       - sibling sub-categories + trending in favourite categories (exploration)
       - collaborative filtering: products liked by users who share your history
       - products matching the user's recent search queries (full-text search)
  2. RANKING  (in memory, only the candidates)
       score = 0.40 content (TF-IDF cosine)  + 0.25 collaborative
             + 0.20 real-time behaviour      + 0.05 popularity
             + 0.10 affinity (category 0.04 / brand 0.03 / price-fit 0.03)
       then a diversity pass (max N items per sub-category).

Cost per request depends on the user's history, not on the catalog size.
"""
import math
from collections import defaultdict

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy import bindparam, select, text

from . import search
from .database import utcnow
from .models import Event, Product
from .taxonomy import COMPLEMENTS, PREF_MAP

EVENT_WEIGHT = {"view": 1.0, "search": 1.5, "cart": 3.0, "purchase": 5.0, "rating": 4.0}
SQL_W = "CASE event_type WHEN 'purchase' THEN 5.0 WHEN 'rating' THEN 4.0 WHEN 'cart' THEN 3.0 WHEN 'search' THEN 1.5 ELSE 1.0 END"
W_CONTENT, W_COLLAB, W_BEHAVIOR, W_POP = 0.40, 0.25, 0.20, 0.05
W_CAT, W_BRAND, W_PRICE = 0.04, 0.03, 0.03
COLS = f"{search.PRODUCT_COLS}, p.popularity"
REPEAT_CATEGORIES = {"grocery", "beauty", "health"}   # consumables: buying again makes sense
OWNED_PENALTY = 0.45                                  # durable goods the user just bought are down-weighted


def event_weight(event_type, value, age_days):
    if event_type == "rating":
        base = EVENT_WEIGHT["rating"] * max(value or 1.0, 1.0) / 5.0        # 5 stars -> 4.0
    elif event_type == "purchase":
        base = EVENT_WEIGHT["purchase"] * min(max(value or 1.0, 1.0), 3.0)  # quantity bought
    else:
        base = EVENT_WEIGHT.get(event_type, 1.0)
    return base * math.exp(-max(age_days, 0.0) / 14.0)                      # recency decay


def _top(d, n):
    return sorted(d.items(), key=lambda kv: -kv[1])[:n]


@search.ttl_cache(600)
def _trending_by_category(db):
    """Top sellers per category (cached 10 min) - used for cold start."""
    out = {}
    for c in search.categories(db, limit=40):
        rows = db.execute(text(f"SELECT {COLS} FROM products p WHERE p.category=:c AND p.stock>0 "
                               "ORDER BY p.popularity DESC LIMIT 12"), {"c": c["name"]}).mappings().all()
        out[c["name"]] = [dict(r) for r in rows]
    return out


class _Profile:
    """What we know about a user, distilled from their event history (newest first)."""

    def __init__(self, hist):
        now = utcnow()
        self.prod_w = defaultdict(float)
        self.cat_w, self.sub_w, self.brand_w = defaultdict(float), defaultdict(float), defaultdict(float)
        self.sub_logprice = {}
        self.interacted, self.purchased, self.behavior = set(), set(), []
        self.owned_subs = set()
        for i, h in enumerate(hist):
            age = (now - h.created_at).total_seconds() / 86400 if h.created_at else 0
            w = event_weight(h.event_type, h.value, age)
            self.prod_w[h.product_id] += w
            self.cat_w[h.category] += w
            self.sub_w[h.subcategory] += w
            self.brand_w[h.brand] += w
            lp = self.sub_logprice.setdefault(h.subcategory, [0.0, 0.0])
            lp[0] += w * math.log(max(h.price, 1.0))
            lp[1] += w
            self.interacted.add(h.product_id)
            if h.event_type == "purchase":
                self.purchased.add(h.product_id)
                if h.category not in REPEAT_CATEGORIES:
                    self.owned_subs.add(h.subcategory)
            if i < 10:  # "real-time" window = the 10 most recent events
                self.behavior.append((h.category, h.subcategory, EVENT_WEIGHT.get(h.event_type, 1.0)))

    def ref_price(self, sub):
        s, w = self.sub_logprice.get(sub, (0.0, 0.0))
        return math.exp(s / w) if w else None


class HybridRecommender:
    def __init__(self, db):
        self.db = db

    # ------------------------------------------------------------ data access
    def _history(self, user_id, limit=300):
        return self.db.execute(
            select(Event.product_id, Event.event_type, Event.value, Event.created_at,
                   Product.category, Product.subcategory, Product.brand, Product.price)
            .join(Product, Product.id == Event.product_id)
            .where(Event.user_id == user_id, Event.product_id.is_not(None))
            .order_by(Event.created_at.desc()).limit(limit)).all()

    def _recent_searches(self, user_id, n=5):
        rows = self.db.execute(
            select(Event.query).where(Event.user_id == user_id, Event.event_type == "search", Event.query != "")
            .order_by(Event.created_at.desc()).limit(n)).all()
        seen, out = set(), []
        for (q,) in rows:
            if q and q.lower() not in seen:
                seen.add(q.lower())
                out.append(q)
        return out

    def _ids(self, sql, **params):
        return self.db.execute(text(sql), params).scalars().all()

    def _load(self, ids):
        ids, rows = list(ids), []
        stmt = text(f"SELECT {COLS} FROM products p WHERE p.id IN :ids").bindparams(bindparam("ids", expanding=True))
        for i in range(0, len(ids), 500):
            rows += [dict(r) for r in self.db.execute(stmt, {"ids": ids[i:i + 500]}).mappings().all()]
        return rows

    # ------------------------------------------------------------ stage 1: candidates
    def _collaborative(self, user_id, prof):
        """Users who touched the same products -> what else they liked, weighted by overlap."""
        pids = [p for p, _ in _top(prof.prod_w, 40)]
        if not pids:
            return {}
        stmt = text(f"SELECT user_id, SUM({SQL_W}) FROM events WHERE product_id IN :p AND user_id != :u "
                    "GROUP BY user_id ORDER BY 2 DESC LIMIT 60").bindparams(bindparam("p", expanding=True))
        sim = {r[0]: float(r[1]) for r in self.db.execute(stmt, {"p": pids, "u": user_id}).all()}
        if not sim:
            return {}
        stmt = text(f"SELECT user_id, product_id, {SQL_W} FROM events WHERE user_id IN :us AND product_id IS NOT NULL"
                    ).bindparams(bindparam("us", expanding=True))
        score = defaultdict(float)
        for uid, pid, w in self.db.execute(stmt, {"us": list(sim)}).all():
            if pid not in prof.interacted:
                score[pid] += sim[uid] * float(w)
        return score

    def _candidates(self, user_id, prof, searches):
        cands = set()

        def add(ids):
            cands.update(i for i in ids if i not in prof.interacted)

        top_subs = [s for s, _ in _top(prof.sub_w, 4)]
        top_cats = [c for c, _ in _top(prof.cat_w, 3)]
        top_brands = [b for b, _ in _top(prof.brand_w, 3)]
        for s in top_subs:
            add(self._ids("SELECT id FROM products WHERE subcategory=:s AND stock>0 ORDER BY popularity DESC LIMIT 60", s=s))
            for b in top_brands:
                add(self._ids("SELECT id FROM products WHERE subcategory=:s AND brand=:b AND stock>0 "
                              "ORDER BY popularity DESC LIMIT 15", s=s, b=b))
        for c in top_cats:
            add(self._ids("SELECT id FROM products WHERE category=:c AND stock>0 ORDER BY popularity DESC LIMIT 40", c=c))
            siblings = [x["name"] for x in search.subcategories(self.db, c, 12) if x["name"] not in top_subs][:4]
            for s in siblings:  # exploration: neighbouring product types
                add(self._ids("SELECT id FROM products WHERE subcategory=:s AND stock>0 ORDER BY popularity DESC LIMIT 12", s=s))
        collab = self._collaborative(user_id, prof)
        add([p for p, _ in _top(collab, 150)])
        for q in searches[:3]:
            rows, _ = search.search_products(self.db, q=q, sort="popular", limit=30)
            add([r["id"] for r in rows])
        return cands, collab

    # ------------------------------------------------------------ stage 2: ranking
    @staticmethod
    def _doc(p):
        return f"{p['category']} {p['subcategory']} {p['subcategory']} {p['brand']} {p['tags']} {p['description']}"

    def _rank(self, prof, cand_rows, collab, limit):
        n = len(cand_rows)
        seed_rows = self._load([p for p, _ in _top(prof.prod_w, 40)])
        seed_w = np.array([prof.prod_w[r["id"]] for r in seed_rows])

        # content: TF-IDF fit on candidates + the user's seed products (hundreds of docs, not millions)
        vec = TfidfVectorizer(stop_words="english", sublinear_tf=True)
        M = vec.fit_transform([self._doc(p) for p in cand_rows] + [self._doc(p) for p in seed_rows])
        Mc, Ms = M[:n], M[n:]
        content = np.zeros(n)
        if len(seed_rows) and seed_w.sum() > 0:
            user_vec = np.asarray(Ms.T.dot(seed_w)).reshape(1, -1)
            content = cosine_similarity(user_vec, Mc)[0]

        col = np.array([collab.get(p["id"], 0.0) for p in cand_rows])
        if col.max() > 0:
            col = col / col.max()

        beh = np.zeros(n)
        for cat, sub, w in prof.behavior:
            for i, p in enumerate(cand_rows):
                if p["subcategory"] == sub:
                    beh[i] += w
                elif p["category"] == cat:
                    beh[i] += 0.4 * w
        if beh.max() > 0:
            beh = beh / beh.max()

        pop = np.array([p["popularity"] or 0 for p in cand_rows], dtype=float)
        pop = pop / pop.max() if pop.max() > 0 else pop

        def norm(d):
            m = max(d.values()) if d else 0
            return {k: v / m for k, v in d.items()} if m else {}
        cat_aff, brand_aff = norm(prof.cat_w), norm(prof.brand_w)
        aff_cat = np.array([cat_aff.get(p["category"], 0.0) for p in cand_rows])
        aff_brand = np.array([brand_aff.get(p["brand"], 0.0) for p in cand_rows])
        fit = np.full(n, 0.5)
        for i, p in enumerate(cand_rows):
            ref = prof.ref_price(p["subcategory"])
            if ref:  # 1.0 at the user's usual price, decaying with log-distance
                fit[i] = math.exp(-abs(math.log(max(p["price"], 1.0) / ref)))

        score = (W_CONTENT * content + W_COLLAB * col + W_BEHAVIOR * beh + W_POP * pop
                 + W_CAT * aff_cat + W_BRAND * aff_brand + W_PRICE * fit)

        owned = np.array([OWNED_PENALTY if p["subcategory"] in prof.owned_subs else 1.0 for p in cand_rows])
        score = score * owned

        # diversity: at most `cap` items per sub-category in the visible list
        cap = max(2, math.ceil(limit / 3))
        per_sub, picked, spill = defaultdict(int), [], []
        for i in np.argsort(-score):
            sub = cand_rows[i]["subcategory"]
            if per_sub[sub] < cap and len(picked) < limit:
                per_sub[sub] += 1
                picked.append(cand_rows[i])
            else:
                spill.append(cand_rows[i])
        return (picked + spill)[:limit]

    # ------------------------------------------------------------ cold start
    def _pref_categories(self, user_id):
        row = self.db.execute(text("SELECT preferences FROM users WHERE id=:u"), {"u": user_id}).first()
        cats = []
        for w in (row[0] if row and row[0] else "").lower().replace(";", ",").split(","):
            w = w.strip()
            for c in PREF_MAP.get(w, [w]):
                if c not in cats:
                    cats.append(c)
        return cats

    def cold_start(self, user_id, limit=8, exclude=()):
        """No history yet: best sellers, the user's preferred categories first, round-robin."""
        trend = _trending_by_category(self.db)
        pref = [c for c in self._pref_categories(user_id) if c in trend]
        order = pref + [c for c in trend if c not in pref]
        out, depth = [], 0
        while len(out) < limit and depth < 12:
            for c in order:
                if depth < len(trend[c]) and trend[c][depth]["id"] not in exclude:
                    out.append(trend[c][depth])
                    if len(out) >= limit:
                        break
            depth += 1
        return out

    # ------------------------------------------------------------ public API
    def recommend(self, user_id, limit=8):
        hist = self._history(user_id)
        searches = self._recent_searches(user_id)
        if not hist:
            head = []
            if searches:
                head, _ = search.search_products(self.db, q=searches[0], sort="popular", limit=max(2, limit // 2))
            return (head + self.cold_start(user_id, limit, {h["id"] for h in head}))[:limit]
        prof = _Profile(hist)
        cands, collab = self._candidates(user_id, prof, searches)
        rows = [r for r in self._load(cands) if r["stock"] > 0] if cands else []
        if not rows:
            return self.cold_start(user_id, limit, prof.interacted)
        return self._rank(prof, rows, collab, limit)

    def cross_sell(self, user_id, limit=4):
        """Complementary products (phone -> case, charger, earbuds ...) from the catalog taxonomy."""
        hist = self._history(user_id, 100)
        if not hist:
            return self.cold_start(user_id, limit)
        prof = _Profile(hist)
        owned = {h.subcategory for h in hist if h.event_type == "purchase"}
        comp = defaultdict(float)
        for sub, w in prof.sub_w.items():
            for c in COMPLEMENTS.get(sub, []):
                if c not in owned:
                    comp[c] += w
        buckets = []
        for sub, _ in _top(comp, limit):
            ids = self._ids("SELECT id FROM products WHERE subcategory=:s AND stock>0 ORDER BY popularity DESC LIMIT 3", s=sub)
            buckets.append([r for r in self._load(ids) if r["id"] not in prof.interacted])
        out = _round_robin(buckets, limit)
        if len(out) < limit:  # imported catalogs without taxonomy fall back to plain recommendations
            have = {r["id"] for r in out}
            out += [r for r in self.recommend(user_id, limit * 2)
                    if r["id"] not in have and r["id"] not in prof.purchased][:limit - len(out)]
        return out[:limit]

    def upsell(self, user_id, limit=4):
        """Better / pricier versions of what the user is looking at: same type, +15%..+200%, well rated."""
        hist = self._history(user_id, 100)
        if not hist:
            return sorted(self.cold_start(user_id, limit * 2), key=lambda p: -p["price"])[:limit]
        prof = _Profile(hist)
        buckets = []
        for sub, _ in _top(prof.sub_w, limit):
            ref = prof.ref_price(sub)
            if not ref:
                continue
            ids = self._ids("SELECT id FROM products WHERE subcategory=:s AND stock>0 AND rating>=4.0 "
                            "AND price BETWEEN :lo AND :hi ORDER BY popularity DESC LIMIT 3",
                            s=sub, lo=ref * 1.15, hi=ref * 3.0)
            buckets.append([r for r in self._load(ids) if r["id"] not in prof.interacted])
        out = _round_robin(buckets, limit)
        if len(out) < limit:
            have = {r["id"] for r in out}
            premium = sorted(self.recommend(user_id, limit * 4), key=lambda p: (-p["rating"], -p["price"]))
            out += [r for r in premium if r["id"] not in have][:limit - len(out)]
        return out[:limit]


def _round_robin(buckets, limit):
    out = []
    for depth in range(3):
        for b in buckets:
            if depth < len(b) and len(out) < limit:
                out.append(b[depth])
    return out
