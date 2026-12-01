import os
import re
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from . import search
from .images import product_svg
from .database import Base, engine, get_db
from .models import User, Event, Order, OrderItem
from .schemas import ProductOut, ProductPage, EventIn, ChatIn, ChatOut, CheckoutIn
from .recommender import HybridRecommender
from .chatbot import ShoppingChatbot
from .payments import process_payment

Base.metadata.create_all(bind=engine)
search.ensure_search_ready(engine)

app = FastAPI(title="SmartShop AI API", version="3.0.0")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "SmartShop AI", "version": "3.0.0"}


@app.get("/api/stats")
def stats(db: Session = Depends(get_db)):
    return search.stats(db)


@app.get("/api/users")
def users(limit: int = 20, db: Session = Depends(get_db)):
    return db.query(User).order_by(User.id).limit(min(limit, 100)).all()


@app.get("/api/categories")
def categories(db: Session = Depends(get_db)):
    return search.categories(db)


@app.get("/api/subcategories")
def subcategories(category: str, db: Session = Depends(get_db)):
    return search.subcategories(db, category)


@app.get("/api/suggest")
def suggest(q: str = "", db: Session = Depends(get_db)):
    return search.suggest(db, q)


@app.get("/api/products", response_model=ProductPage)
def products(q: str = "", category: str = "", subcategory: str = "", min_price: float = 0, max_price: float = 0,
             min_rating: float = 0, sort: str = "popular", in_stock: bool = False,
             limit: int = Query(24, ge=1, le=search.MAX_LIMIT), offset: int = Query(0, ge=0, le=search.MAX_OFFSET),
             db: Session = Depends(get_db)):
    """Paginated search / browse. Works on millions of rows: FTS5 + indexed filters, no COUNT(*)."""
    if sort == "relevance":
        sort = "popular"
    rows, more = search.search_products(db, q=q, category=category, subcategory=subcategory, min_price=min_price,
                                        max_price=max_price, min_rating=min_rating, sort=sort, limit=limit,
                                        offset=offset, in_stock=in_stock)
    return {"items": rows, "has_more": more, "next_offset": offset + len(rows) if more else None}


PHOTO_DIR = Path(os.getenv("PRODUCT_PHOTO_DIR") or Path(__file__).resolve().parent.parent / "static" / "product_photos")
_NO_PHOTO = {"Cache-Control": "public, max-age=3600"}


@app.get("/api/photos/{slug}")
def product_photo(slug: str):
    """Real product photo for a product TYPE (e.g. 'smartwatch', 'running-shoes').

    Files live in backend/static/product_photos/<slug>.jpg|png|webp  (fill them with
    `python tools/fetch_product_photos.py`). 404 -> the UI falls back to the generated image."""
    if re.fullmatch(r"[a-z0-9-]{1,80}", slug):
        for ext, mime in ((".jpg", "image/jpeg"), (".png", "image/png"), (".webp", "image/webp")):
            f = PHOTO_DIR / (slug + ext)
            if f.is_file():
                return FileResponse(f, media_type=mime, headers={"Cache-Control": "public, max-age=86400"})
    return Response(status_code=404, headers=_NO_PHOTO)


@app.get("/api/products/{product_id}/image.svg")
def product_image(product_id: int, db: Session = Depends(get_db)):
    """Generated product picture (always available, no external image host needed)."""
    item = search.get_product(db, product_id) or {}
    svg = product_svg(product_id, item.get("category", ""), item.get("subcategory", ""),
                      item.get("brand", ""), item.get("name", ""))
    return Response(svg, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/api/products/{product_id}", response_model=ProductOut)
def product(product_id: int, db: Session = Depends(get_db)):
    item = search.get_product(db, product_id)
    if not item:
        raise HTTPException(404, "Product not found")
    return item


def _need_user(db, user_id):
    if not db.query(User).filter(User.id == user_id).first():
        raise HTTPException(404, "User not found")


@app.get("/api/recommendations/{user_id}", response_model=list[ProductOut])
def recommendations(user_id: int, limit: int = 8, db: Session = Depends(get_db)):
    _need_user(db, user_id)
    return HybridRecommender(db).recommend(user_id, max(1, min(limit, 48)))


@app.get("/api/recommendations/{user_id}/cross-sell", response_model=list[ProductOut])
def cross_sell(user_id: int, limit: int = 4, db: Session = Depends(get_db)):
    _need_user(db, user_id)
    return HybridRecommender(db).cross_sell(user_id, max(1, min(limit, 24)))


@app.get("/api/recommendations/{user_id}/upsell", response_model=list[ProductOut])
def upsell(user_id: int, limit: int = 4, db: Session = Depends(get_db)):
    _need_user(db, user_id)
    return HybridRecommender(db).upsell(user_id, max(1, min(limit, 24)))


@app.post("/api/events")
def event(payload: EventIn, db: Session = Depends(get_db)):
    _need_user(db, payload.user_id)
    if payload.product_id and not search.get_product(db, payload.product_id):
        raise HTTPException(404, "Product not found")
    db.add(Event(user_id=payload.user_id, product_id=payload.product_id,
                 event_type=payload.event_type, value=payload.value, query=payload.query))
    db.commit()
    return {"message": "Behavior event recorded", "event_type": payload.event_type}


@app.post("/api/chat", response_model=ChatOut)
def chat(payload: ChatIn, db: Session = Depends(get_db)):
    bot = ShoppingChatbot(db, HybridRecommender(db))
    reply, items = bot.reply(payload.user_id, payload.message)
    return {"reply": reply, "products": items}


@app.get("/api/users/{user_id}/activity")
def activity(user_id: int, db: Session = Depends(get_db)):
    rows = db.execute(text(
        "SELECT e.id, e.event_type, e.product_id, e.query, e.value, e.created_at, p.name "
        "FROM events e LEFT JOIN products p ON p.id = e.product_id WHERE e.user_id = :u "
        "ORDER BY e.created_at DESC LIMIT 30"), {"u": user_id}).all()
    return [{"id": r[0], "event_type": r[1], "product_id": r[2], "query": r[3], "value": r[4],
             "created_at": str(r[5]).replace(" ", "T"), "product_name": r[6]} for r in rows]


# ---------------- Payment & orders ----------------
@app.post("/api/payments/checkout")
def checkout(payload: CheckoutIn, db: Session = Depends(get_db)):
    _need_user(db, payload.user_id)
    if not payload.items:
        raise HTTPException(400, "Cart is empty")
    if len(payload.address.strip()) < 8:
        raise HTTPException(400, "Please enter a full delivery address")
    lines, total = [], 0.0
    for it in payload.items:
        p = search.get_product(db, it.product_id)
        if not p:
            raise HTTPException(404, f"Product {it.product_id} not found")
        qty = max(1, min(it.qty, 10))
        if p["stock"] < qty:
            raise HTTPException(400, f"Only {p['stock']} left of {p['name']}")
        lines.append((p, qty))
        total += p["price"] * qty  # price always taken from DB, never from the client
    shipping = 0 if total >= 999 else 49
    grand = round(total + shipping, 2)
    ok, msg, ref = process_payment(payload, grand)
    if not ok:
        raise HTTPException(402, msg)
    order = Order(user_id=payload.user_id, total=grand, method=payload.method,
                  status="placed" if payload.method == "cod" else "paid",
                  address=payload.address, reference=ref)
    db.add(order)
    db.flush()
    for p, qty in lines:
        # atomic stock decrement - safe when two shoppers buy the last item at the same time
        res = db.execute(text("UPDATE products SET stock = stock - :q WHERE id = :i AND stock >= :q"),
                         {"q": qty, "i": p["id"]})
        if res.rowcount != 1:
            db.rollback()
            raise HTTPException(409, f"{p['name']} just sold out - please review your cart")
        db.add(OrderItem(order_id=order.id, product_id=p["id"], name=p["name"], price=p["price"], qty=qty))
        db.add(Event(user_id=payload.user_id, product_id=p["id"], event_type="purchase", value=float(qty)))
    db.commit()
    return {"order_id": order.id, "reference": ref, "total": grand, "shipping": shipping,
            "status": order.status, "message": msg}


@app.get("/api/orders/{user_id}")
def orders(user_id: int, db: Session = Depends(get_db)):
    rows = db.query(Order).filter(Order.user_id == user_id).order_by(Order.created_at.desc()).limit(50).all()
    return [{"id": o.id, "total": o.total, "method": o.method, "status": o.status,
             "reference": o.reference, "address": o.address, "created_at": o.created_at.isoformat(),
             "items": [{"product_id": i.product_id, "name": i.name, "price": i.price, "qty": i.qty}
                       for i in o.items]} for o in rows]
