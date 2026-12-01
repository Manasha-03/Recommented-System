"""Generated product images.

Every product gets a clean, consistent 400x400 SVG picture served from
    GET /api/products/{id}/image.svg

* works offline - no third-party image host, nothing stored per product, so it scales to millions of rows
* the icon is specific to the product type (153 types), the colours follow the category
* each product gets a slightly different look (deterministic from its id) so grids don't look repetitive

For REAL photos, import a CSV that has image URLs (python -m app.import_csv ...) - the frontend uses those first.
"""
from html import escape

from .taxonomy import EMOJI as CATEGORY_EMOJI

# product type (subcategory) -> icon
TYPE_EMOJI = {
    # electronics
    "Smartwatch": "⌚", "Wireless Earbuds": "🎧", "Headphones": "🎧", "Bluetooth Speaker": "🔊", "Laptop": "💻",
    "Wireless Mouse": "🖱️", "Mechanical Keyboard": "⌨️", "Monitor": "🖥️", "Power Bank": "🔋", "Webcam": "📹",
    "Smart TV": "📺", "Digital Camera": "📷", "Tablet": "📱", "WiFi Router": "📡", "Printer": "🖨️", "External SSD": "💾",
    # mobiles
    "Smartphone": "📱", "Feature Phone": "☎️", "Phone Case": "📲", "Tempered Glass": "🛡️", "Mobile Charger": "🔌",
    "USB Cable": "🔌", "Wireless Charger": "⚡", "Tripod": "📸", "Phone Holder": "🤳", "Wired Earphones": "🎧",
    "Memory Card": "💳",
    # fashion
    "Men's T-Shirt": "👕", "Women's Kurti": "👚", "Jeans": "👖", "Formal Shirt": "👔", "Jacket": "🧥", "Hoodie": "🧥",
    "Sneakers": "👟", "Sandals": "👡", "Saree": "🥻", "Backpack": "🎒", "Handbag": "👜", "Sunglasses": "🕶️",
    "Wrist Watch": "⌚", "Belt": "🥋", "Cap": "🧢", "Socks": "🧦",
    # home
    "Desk Lamp": "💡", "Office Chair": "🪑", "Study Table": "🗄️", "Cookware Set": "🍳", "Air Fryer": "🍟",
    "Mixer Grinder": "🥤", "Electric Kettle": "☕", "Bedsheet": "🛏️", "Pillow": "🛌", "Mattress": "🛏️",
    "Vacuum Cleaner": "🧹", "Curtains": "🪟", "Wall Clock": "🕰️", "Storage Box": "📦", "Water Bottle": "💧",
    # beauty
    "Face Serum": "🧴", "Moisturizer": "🧴", "Sunscreen": "🌞", "Face Wash": "🧼", "Lipstick": "💄", "Eyeliner": "🖊️",
    "Nail Polish": "💅", "Perfume": "🌸", "Body Lotion": "🧴", "Shampoo": "🧴", "Hair Oil": "🌿", "Hair Dryer": "💨",
    "Trimmer": "✂️", "Face Mask": "🧖",
    # sports
    "Running Shoes": "👟", "Yoga Mat": "🧘", "Dumbbell Set": "🏋️", "Cricket Bat": "🏏", "Cricket Ball": "🔴",
    "Badminton Racket": "🏸", "Shuttlecock": "🏸", "Football": "⚽", "Cycle": "🚲", "Skipping Rope": "🤸",
    "Resistance Bands": "💪", "Gym Bag": "🎒", "Treadmill": "🏃", "Sports Water Bottle": "🥤",
    # books
    "Programming Book": "📘", "Self-Help Book": "📗", "Finance Book": "💰", "Fiction Novel": "📖",
    "Children's Storybook": "🦁", "Exam Prep Guide": "📝", "Biography": "📜", "Cookbook": "🍲", "Science Book": "🔬",
    "History Book": "🏛️", "Comic Book": "💥", "Notebook": "📓", "Pen Set": "🖋️",
    # grocery
    "Green Tea": "🍵", "Coffee Powder": "☕", "Almonds": "🥜", "Olive Oil": "🫒", "Basmati Rice": "🍚",
    "Spice Mix": "🌶️", "Honey": "🍯", "Instant Noodles": "🍜", "Biscuits": "🍪", "Dark Chocolate": "🍫",
    "Peanut Butter": "🥜", "Breakfast Cereal": "🥣", "Ghee": "🧈",
    # toys
    "Building Blocks": "🧱", "RC Car": "🏎️", "Board Game": "🎲", "Plush Toy": "🧸", "Puzzle": "🧩", "Doll": "🪆",
    "Action Figure": "🦸", "Art & Craft Kit": "🎨", "Educational Toy": "🔤", "Musical Toy": "🎹",
    # automotive
    "Dash Camera": "📹", "Bike Helmet": "⛑️", "Bike Gloves": "🧤", "Car Vacuum Cleaner": "🧹", "Car Seat Cover": "💺",
    "Tyre Inflator": "⚙️", "Car Phone Mount": "📱", "Engine Oil": "🛢️", "Car Polish": "✨", "Reverse Camera": "🚗",
    # health
    "BP Monitor": "🩺", "Whey Protein": "💪", "Multivitamin": "💊", "Omega-3 Capsules": "🐟", "Weighing Scale": "⚖️",
    "Digital Thermometer": "🌡️", "Glucometer": "🩸", "Pulse Oximeter": "❤️", "Massager": "💆", "First Aid Kit": "🩹",
    "Hand Sanitizer": "🧴",
    # jewellery
    "Silver Pendant": "📿", "Gold-plated Earrings": "✨", "Diamond Ring": "💍", "Bangles": "⭕", "Chain Necklace": "📿",
    "Anklet": "🔗", "Bracelet": "📿", "Pearl Set": "🦪", "Cufflinks": "🔘", "Nose Pin": "💎",
}

# category -> (colour A, colour B, accent)
PALETTE = {
    "electronics": ("#dff1ff", "#c9c4ff", "#5b4bff"),
    "mobiles":     ("#e3e9ff", "#d2c8ff", "#4f46e5"),
    "fashion":     ("#ffe4ef", "#ffe9d2", "#e11d74"),
    "home":        ("#e8f0ff", "#f3e4ff", "#7c3aed"),
    "beauty":      ("#ffe3ec", "#f6dcff", "#d946a8"),
    "sports":      ("#dcfce7", "#d9f0ff", "#059669"),
    "books":       ("#fff1d6", "#ffe0d1", "#d97706"),
    "grocery":     ("#e5f8e7", "#fff6cf", "#16a34a"),
    "toys":        ("#fff0cf", "#ffdada", "#ea580c"),
    "automotive":  ("#e6e9ee", "#dbe4f5", "#475569"),
    "health":      ("#ddf7f1", "#e0ecff", "#0d9488"),
    "jewellery":   ("#fff5cc", "#f1e3ff", "#b7791f"),
}
DEFAULT_PALETTE = ("#eef0ff", "#f6e9ff", "#6d5bff")


def _clip(s: str, n: int) -> str:
    s = (s or "").strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def product_svg(product_id: int, category: str = "", subcategory: str = "", brand: str = "", name: str = "") -> str:
    """Return the SVG markup for one product."""
    a, b, accent = PALETTE.get(category, DEFAULT_PALETTE)
    icon = TYPE_EMOJI.get(subcategory) or CATEGORY_EMOJI.get(category) or "🛍️"
    v = int(product_id) % 4                      # 4 gentle layout variants (everything important sits in the middle band so wide crops still look right)
    angle = (0, 1, 1, 0)[v], (1, 1, 0, 0)[v]     # gradient direction
    cx, cy = (120, 300, 330, 90)[v], (110, 90, 310, 320)[v]   # decorative blob position
    label = _clip(subcategory or category, 26)
    brand_txt = _clip((brand or "").upper(), 22)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" width="400" height="400" role="img" aria-label="{escape(_clip(name, 80), quote=True)}">
<defs>
<linearGradient id="g" x1="0" y1="0" x2="{angle[0]}" y2="{angle[1]}"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>
<radialGradient id="p" cx="50%" cy="38%" r="65%"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#ffffff" stop-opacity=".72"/></radialGradient>
<filter id="s" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="14" stdDeviation="14" flood-color="{accent}" flood-opacity=".22"/></filter>
</defs>
<rect width="400" height="400" fill="url(#g)"/>
<circle cx="{cx}" cy="{cy}" r="100" fill="{accent}" opacity=".07"/>
<circle cx="{400 - cx}" cy="{400 - cy}" r="70" fill="{accent}" opacity=".06"/>
<circle cx="200" cy="170" r="88" fill="url(#p)" filter="url(#s)"/>
<text x="200" y="172" font-size="96" text-anchor="middle" dominant-baseline="central" font-family="'Apple Color Emoji','Segoe UI Emoji','Noto Color Emoji','Twemoji Mozilla',sans-serif">{icon}</text>
<text x="200" y="292" font-size="20" font-weight="700" text-anchor="middle" fill="{accent}" font-family="Inter,'Segoe UI',Arial,sans-serif" letter-spacing="2">{escape(brand_txt)}</text>
<text x="200" y="316" font-size="15" text-anchor="middle" fill="{accent}" opacity=".75" font-family="Inter,'Segoe UI',Arial,sans-serif">{escape(label)}</text>
</svg>"""
