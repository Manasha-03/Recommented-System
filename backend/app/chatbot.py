import re

from . import search

CATEGORIES = {
    "electronics": ["electronic", "laptop", "headphone", "gadget", "earbud", "speaker", "tv", "camera"],
    "mobiles": ["mobile", "phone", "smartphone", "charger"],
    "fashion": ["fashion", "clothes", "shirt", "jacket", "dress", "jeans", "shoes", "sneaker"],
    "home": ["home", "furniture", "kitchen", "decor", "chair", "lamp"],
    "beauty": ["beauty", "skincare", "makeup", "perfume", "serum"],
    "sports": ["sport", "fitness", "gym", "yoga", "cricket"],
    "books": ["book", "novel", "read", "notebook"],
    "grocery": ["grocery", "food", "snack", "coffee", "tea"],
    "toys": ["toy", "game", "lego", "puzzle"],
    "automotive": ["car", "bike", "automotive", "helmet"],
    "health": ["health", "vitamin", "wellness", "medical", "protein"],
    "jewellery": ["jewel", "ring", "necklace", "gold", "silver", "earring"],
}
# plain words shoppers use -> exact catalog product type (so "phones" returns phones, not phone cases)
ALIASES = {"phone": "Smartphone", "phones": "Smartphone", "smartphone": "Smartphone", "smartphones": "Smartphone",
           "mobile": "Smartphone", "mobiles": "Smartphone", "laptop": "Laptop", "laptops": "Laptop",
           "headphone": "Headphones", "headphones": "Headphones", "earbuds": "Wireless Earbuds",
           "watch": "Smartwatch", "watches": "Smartwatch", "tv": "Smart TV", "tvs": "Smart TV",
           "shoes": "Running Shoes", "sneakers": "Sneakers", "perfume": "Perfume", "perfumes": "Perfume"}
STOP = set("show me find get want need looking for some a an the products product items please i to buy under below "
           "above over less than within upto up max best top cheap cheapest lowest budget popular highest rated "
           "with and or of in on my is are".split())


class ShoppingChatbot:
    def __init__(self, db, recommender):
        self.db = db
        self.recommender = recommender

    @staticmethod
    def _budget(text):
        m = re.search(r"(?:under|below|less than|within|upto|up to|max)\s*(?:₹|rs\.?|inr|\$)?\s*(\d[\d,]*)", text)
        return float(m.group(1).replace(",", "")) if m else None

    @staticmethod
    def _min_budget(text):
        m = re.search(r"(?:above|over|more than|at least|min)\s*(?:₹|rs\.?|inr|\$)?\s*(\d[\d,]*)", text)
        return float(m.group(1).replace(",", "")) if m else None

    def _find(self, words, **kw):
        rows, _ = search.search_products(self.db, q=" ".join(words), limit=6, **kw)
        if not rows and len(words) > 1:   # relax AND -> OR so partial matches still help
            rows, _ = search.search_products(self.db, q=" ".join(words), limit=6, match_mode="or", **kw)
        return rows

    def reply(self, user_id, message):
        text = message.lower().strip()

        if re.search(r"\b(hello|hi|hey|help)\b", text) and len(text.split()) <= 4:
            return ("Hi! I'm your SmartShop assistant 👋 Ask me to find any product, filter by budget "
                    "(e.g. 'phones under 20000'), or say 'recommend for me'."), []
        if re.search(r"payment|pay |upi|\bcod\b|refund|checkout", text):
            return ("We accept Card, UPI, Net Banking and Cash on Delivery. Add items to your cart and hit "
                    "Checkout. Demo card: 4242 4242 4242 4242, any future expiry, any CVV."), []
        if re.search(r"\border|track|delivery", text):
            return "Open 'Orders' in the top menu to see your orders and payment references.", []
        if any(x in text for x in ["cross", "accessor", "complement", "goes with"]):
            return "Complementary picks to go with your recent activity:", self.recommender.cross_sell(user_id, 6)
        if any(x in text for x in ["upgrade", "premium", "upsell", "luxury"]):
            return "Premium upgrade options for you:", self.recommender.upsell(user_id, 6)
        if re.search(r"recommend|suggest|for me|what should", text):
            return "Based on your activity, I think you'll like these:", self.recommender.recommend(user_id, 6)

        budget, min_budget = self._budget(text), self._min_budget(text)
        cat = next((c for c, kws in CATEGORIES.items() if c in text or any(k in text for k in kws)), None)
        words = [w for w in re.findall(r"[a-z0-9]+", text) if w not in STOP and len(w) > 2 and not w.isdigit()]
        sort = "price_asc" if any(x in text for x in ["cheap", "lowest", "budget"]) else \
               "rating" if any(x in text for x in ["highest rated", "top rated"]) else "popular"
        kw = dict(max_price=budget or 0, min_price=min_budget or 0, sort=sort)

        # words that only restate the category ("phones", "books") -> browse the category instead of text search
        cat_words = set(CATEGORIES.get(cat, [])) | {cat} if cat else set()
        leftover = [w for w in words if not any(w.startswith(k) or k.startswith(w) for k in cat_words)]
        rows = []
        alias = next((ALIASES[w] for w in re.findall(r"[a-z0-9]+", text) if w in ALIASES), None)
        if alias and not [w for w in words if w not in ALIASES]:
            rows, _ = search.search_products(self.db, subcategory=alias, limit=6, **kw)
            cat = None
        if rows:
            pass
        elif cat and not leftover:
            rows, _ = search.search_products(self.db, category=cat, limit=6, **kw)
        elif words:
            rows = self._find(words, **kw)
        if not rows and (budget or min_budget or sort != "popular"):
            rows, _ = search.search_products(self.db, category=cat or "", limit=6, **kw)

        if rows:
            label = f" in {cat}" if cat and not leftover else (f" ({alias})" if alias and not cat else "")
            extra = f" under ₹{budget:,.0f}" if budget else ""
            return f"I found {len(rows)} great match(es){label}{extra}:", rows
        return ("I couldn't find an exact match. Try a product name or a category like electronics, mobiles, "
                "fashion, home, beauty, sports, books, grocery, toys, automotive, health or jewellery."), []
