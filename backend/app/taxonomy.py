"""Catalog taxonomy used by the synthetic catalog generator, the recommender
(cross-sell complements) and the search suggestions.

Brand names are FICTIONAL placeholders so that generated products never
pretend to be real products from real companies. Real data can be loaded with
`python -m app.import_csv`.

A product type is a tuple:
    (subcategory, min_price_inr, max_price_inr, image_keyword, tags, complements)
"""

# share of the catalog per category (sums to 1.0)
CATEGORY_WEIGHT = {
    "electronics": 0.14, "mobiles": 0.08, "fashion": 0.20, "home": 0.12,
    "beauty": 0.08, "sports": 0.06, "books": 0.08, "grocery": 0.08,
    "toys": 0.05, "automotive": 0.03, "health": 0.04, "jewellery": 0.04,
}

EMOJI = {"electronics": "🎧", "mobiles": "📱", "fashion": "👕", "home": "🏠", "beauty": "💄",
         "sports": "🏏", "books": "📚", "grocery": "🛒", "toys": "🧸", "automotive": "🚗",
         "health": "💊", "jewellery": "💍"}

BRANDS = {
    "electronics": ["Nexora", "Zentro", "Auralux", "Voltix", "Pixelon", "Orbitek", "Sonara", "Kryon",
                    "Lumina", "Techvana", "Soundrix", "Gadgetron", "Bytewave", "Vantix"],
    "mobiles": ["Vivano", "Realix", "Quantix", "Novatel", "Infinex", "Tecnix", "Ozone", "Primo", "Axion", "Lyra"],
    "fashion": ["Urbanique", "Threadly", "Denimo", "Stridea", "Kalaa", "Vastra", "Loomix", "Trendora",
                "Fabrico", "Ethnica", "Wearwell", "Bluecrest"],
    "home": ["Homevia", "Cozynest", "Kitchora", "Furnico", "Lumeo", "Sleepora", "Aeroline", "Brightnest",
             "Wovenly", "Dwellio", "Hearthly", "Purelux", "Casalo"],
    "beauty": ["Glowra", "Dermiva", "Lumiere", "Purevana", "Auralis", "Velvetique", "Botanica", "Bellara",
               "Skinova", "Rosette"],
    "sports": ["Stridex", "Fitora", "Pulsar", "Athlix", "Gripzone", "Zenith", "Rallyx", "Endura", "Kinetic", "Peakfit"],
    "books": ["Nilgiri Press", "Lotus House", "Bluebird Books", "Ashoka Publishing", "Kaveri Books",
              "Orchid Press", "Harbor & Pine", "Redwood Press"],
    "grocery": ["Farmora", "Naturoot", "Greenvale", "Harvestly", "Spicera", "Organica", "Pureroot",
                "Sunbasket", "Tastora", "Bhoomi Fresh"],
    "toys": ["Funnix", "Playora", "Kidoza", "Brainbox", "Toyverse", "Jollyland", "Bricko", "Wonderix", "Tinkerly", "Zippy"],
    "automotive": ["Roadmate", "Autovia", "Torquex", "Ridegear", "Drivora", "Motoguard", "Wheelix", "Gearlock"],
    "health": ["Vitalia", "Wellora", "Healthify", "Nutrivo", "Curelife", "Medora", "Bodyfuel", "Pulsecare", "Herbalix"],
    "jewellery": ["Auraa", "Swarnika", "Gemora", "Silvara", "Rubyleaf", "Zariya", "Heeraa", "Kundan Co", "Pearlique"],
}

TYPES = {
    "electronics": [
        ("Smartwatch", 1500, 35000, "smartwatch", "smartwatch wearable fitness tracker bluetooth watch", ["Wireless Earbuds", "Power Bank"]),
        ("Wireless Earbuds", 799, 19999, "earbuds", "earbuds wireless bluetooth audio music tws", ["Power Bank", "Smartphone"]),
        ("Headphones", 999, 29999, "headphones", "headphones audio wireless bluetooth noise cancelling music", ["Bluetooth Speaker", "Power Bank"]),
        ("Bluetooth Speaker", 799, 24999, "speaker", "speaker bluetooth audio music portable wireless", ["Headphones", "Power Bank"]),
        ("Laptop", 24999, 180000, "laptop", "laptop computer work student notebook", ["Backpack", "Wireless Mouse", "Mechanical Keyboard", "External SSD"]),
        ("Wireless Mouse", 299, 4999, "computer-mouse", "mouse wireless computer office ergonomic", ["Mechanical Keyboard", "Backpack"]),
        ("Mechanical Keyboard", 1299, 14999, "keyboard", "keyboard mechanical coding gaming typing", ["Wireless Mouse", "Monitor"]),
        ("Monitor", 6999, 60000, "monitor", "monitor display computer screen led", ["Mechanical Keyboard", "Webcam"]),
        ("Power Bank", 599, 5999, "powerbank", "powerbank charger battery travel portable", ["USB Cable", "Wireless Earbuds"]),
        ("Webcam", 999, 9999, "webcam", "webcam camera video conferencing streaming", ["Headphones", "Monitor"]),
        ("Smart TV", 9999, 150000, "television", "tv television smart led 4k streaming", ["Bluetooth Speaker", "WiFi Router"]),
        ("Digital Camera", 24999, 150000, "camera", "camera digital photography dslr mirrorless lens", ["Memory Card", "Tripod"]),
        ("Tablet", 8999, 90000, "tablet", "tablet ipad android learning drawing", ["Phone Case", "Wireless Earbuds"]),
        ("WiFi Router", 799, 12999, "router", "router wifi internet network broadband", ["Smart TV", "Laptop"]),
        ("Printer", 3999, 35000, "printer", "printer inkjet laser office scanner", ["Notebook"]),
        ("External SSD", 2999, 18999, "ssd", "ssd storage drive portable backup", ["Laptop", "USB Cable"]),
    ],
    "mobiles": [
        ("Smartphone", 6999, 149999, "smartphone", "phone mobile smartphone android 5g camera", ["Phone Case", "Tempered Glass", "Mobile Charger", "Wireless Earbuds"]),
        ("Feature Phone", 999, 3999, "mobilephone", "phone mobile keypad basic dual sim", ["Mobile Charger"]),
        ("Phone Case", 199, 1999, "phonecase", "phone case cover protector mobile accessory", ["Tempered Glass"]),
        ("Tempered Glass", 99, 799, "phone-screen", "phone screen guard protector tempered glass mobile accessory", ["Phone Case"]),
        ("Mobile Charger", 299, 2999, "charger", "charger fast charging adapter mobile accessory", ["USB Cable", "Power Bank"]),
        ("USB Cable", 99, 999, "cable", "cable usb type-c lightning charging data mobile accessory", ["Mobile Charger"]),
        ("Wireless Charger", 799, 3999, "wireless-charger", "wireless charger qi pad mobile accessory", ["Phone Case"]),
        ("Tripod", 299, 2999, "tripod", "tripod selfie stick stand photography mobile accessory", ["Smartphone"]),
        ("Phone Holder", 199, 1499, "phone-holder", "phone holder mount stand desk mobile accessory", ["Smartphone"]),
        ("Wired Earphones", 199, 1499, "earphones", "earphones wired headset audio mobile accessory", ["Smartphone"]),
        ("Memory Card", 299, 3999, "sdcard", "memory card sd microsd storage mobile camera", ["Smartphone", "Digital Camera"]),
    ],
    "fashion": [
        ("Men's T-Shirt", 299, 2499, "tshirt", "tshirt shirt clothes men cotton casual", ["Jeans", "Sneakers"]),
        ("Women's Kurti", 399, 3999, "kurti", "kurti ethnic clothes women festive", ["Handbag", "Sandals"]),
        ("Jeans", 699, 4999, "jeans", "jeans denim pants clothes casual", ["Belt", "Men's T-Shirt"]),
        ("Formal Shirt", 599, 3999, "formal-shirt", "shirt formal office clothes men", ["Belt", "Wrist Watch"]),
        ("Jacket", 999, 8999, "jacket", "jacket winter casual clothes outerwear", ["Jeans", "Sneakers"]),
        ("Hoodie", 599, 3999, "hoodie", "hoodie sweatshirt winter casual clothes", ["Jeans", "Cap"]),
        ("Sneakers", 799, 9999, "sneakers", "sneakers shoes casual footwear", ["Socks", "Jeans"]),
        ("Sandals", 299, 2999, "sandals", "sandals footwear casual slippers", ["Socks"]),
        ("Saree", 799, 14999, "saree", "saree ethnic clothes women festive silk", ["Women's Kurti", "Gold-plated Earrings"]),
        ("Backpack", 599, 5999, "backpack", "backpack bag travel college laptop", ["Laptop", "Sneakers"]),
        ("Handbag", 599, 7999, "handbag", "handbag bag purse women fashion", ["Sunglasses", "Wrist Watch"]),
        ("Sunglasses", 299, 5999, "sunglasses", "sunglasses eyewear uv fashion accessory", ["Cap"]),
        ("Wrist Watch", 799, 24999, "wristwatch", "watch wrist analog fashion accessory", ["Belt"]),
        ("Belt", 299, 2499, "belt", "belt leather accessory formal", ["Jeans"]),
        ("Cap", 199, 1499, "cap", "cap hat baseball accessory", ["Sunglasses"]),
        ("Socks", 99, 799, "socks", "socks cotton footwear accessory", ["Sneakers"]),
    ],
    "home": [
        ("Desk Lamp", 499, 4999, "desk-lamp", "lamp desk study led light", ["Office Chair", "Study Table"]),
        ("Office Chair", 3999, 29999, "office-chair", "chair ergonomic office furniture work", ["Study Table", "Desk Lamp"]),
        ("Study Table", 2999, 24999, "desk", "table desk study office furniture work", ["Office Chair", "Desk Lamp"]),
        ("Cookware Set", 1299, 14999, "cookware", "cookware kitchen pan cooking nonstick", ["Mixer Grinder"]),
        ("Air Fryer", 2999, 14999, "air-fryer", "airfryer kitchen appliance cooking oil-free", ["Cookware Set"]),
        ("Mixer Grinder", 1499, 9999, "blender", "mixer grinder kitchen appliance blender", ["Cookware Set"]),
        ("Electric Kettle", 499, 3999, "kettle", "kettle electric kitchen appliance tea", ["Cookware Set"]),
        ("Bedsheet", 499, 4999, "bedsheet", "bedsheet bedroom linen cotton decor", ["Pillow", "Mattress"]),
        ("Pillow", 299, 2499, "pillow", "pillow bedroom sleep comfort", ["Bedsheet"]),
        ("Mattress", 4999, 39999, "mattress", "mattress bedroom sleep foam orthopedic", ["Bedsheet", "Pillow"]),
        ("Vacuum Cleaner", 2999, 39999, "vacuum", "vacuum cleaner robot appliance cleaning", ["Storage Box"]),
        ("Curtains", 499, 4999, "curtains", "curtains window decor home bedroom", ["Wall Clock"]),
        ("Wall Clock", 299, 3999, "wall-clock", "clock wall decor home", ["Curtains"]),
        ("Storage Box", 199, 2499, "storage-box", "storage box organizer home container", ["Vacuum Cleaner"]),
        ("Water Bottle", 199, 1999, "water-bottle", "bottle water steel insulated flask", ["Yoga Mat"]),
    ],
    "beauty": [
        ("Face Serum", 299, 2999, "serum", "serum skincare vitamin face glow", ["Moisturizer", "Sunscreen"]),
        ("Moisturizer", 199, 1999, "moisturizer", "moisturizer skincare cream face hydrating", ["Sunscreen", "Face Wash"]),
        ("Sunscreen", 249, 1799, "sunscreen", "sunscreen spf skincare protection", ["Moisturizer"]),
        ("Face Wash", 99, 799, "facewash", "face wash cleanser skincare", ["Moisturizer", "Face Serum"]),
        ("Lipstick", 199, 1999, "lipstick", "lipstick makeup cosmetics matte", ["Eyeliner", "Nail Polish"]),
        ("Eyeliner", 99, 899, "eyeliner", "eyeliner makeup cosmetics kajal", ["Lipstick"]),
        ("Nail Polish", 79, 699, "nailpolish", "nail polish makeup cosmetics", ["Lipstick"]),
        ("Perfume", 499, 7999, "perfume", "perfume fragrance scent eau de parfum", ["Body Lotion"]),
        ("Body Lotion", 199, 1499, "lotion", "lotion body skincare moisturizing", ["Perfume"]),
        ("Shampoo", 149, 1499, "shampoo", "shampoo hair care cleanser", ["Hair Oil"]),
        ("Hair Oil", 99, 999, "hair-oil", "hair oil care coconut growth", ["Shampoo"]),
        ("Hair Dryer", 699, 4999, "hairdryer", "hair dryer styling grooming ionic", ["Shampoo"]),
        ("Trimmer", 499, 3999, "trimmer", "trimmer grooming beard shaver men", ["Face Wash"]),
        ("Face Mask", 49, 599, "facemask", "face mask sheet skincare glow", ["Face Serum"]),
    ],
    "sports": [
        ("Running Shoes", 999, 12999, "running-shoes", "shoes running fitness sports training", ["Socks", "Sports Water Bottle"]),
        ("Yoga Mat", 299, 2999, "yoga-mat", "yoga mat fitness exercise nonslip", ["Resistance Bands"]),
        ("Dumbbell Set", 999, 14999, "dumbbell", "dumbbell gym weights fitness strength", ["Gym Bag", "Whey Protein"]),
        ("Cricket Bat", 699, 14999, "cricket-bat", "cricket bat sports willow outdoor", ["Cricket Ball"]),
        ("Cricket Ball", 99, 999, "cricket-ball", "cricket ball leather sports outdoor", ["Cricket Bat"]),
        ("Badminton Racket", 399, 6999, "badminton", "badminton racket sports shuttle graphite", ["Shuttlecock"]),
        ("Shuttlecock", 149, 1499, "shuttlecock", "shuttlecock badminton sports feather", ["Badminton Racket"]),
        ("Football", 299, 2999, "football", "football soccer sports ball outdoor", ["Running Shoes"]),
        ("Cycle", 4999, 39999, "bicycle", "cycle bicycle bike fitness commute gear", ["Bike Helmet"]),
        ("Skipping Rope", 99, 799, "jumprope", "skipping rope fitness cardio exercise", ["Yoga Mat"]),
        ("Resistance Bands", 199, 1499, "resistance-band", "resistance bands fitness exercise workout", ["Yoga Mat"]),
        ("Gym Bag", 499, 3999, "gym-bag", "gym bag duffel sports fitness", ["Dumbbell Set"]),
        ("Treadmill", 14999, 79999, "treadmill", "treadmill running fitness cardio home gym", ["Running Shoes"]),
        ("Sports Water Bottle", 149, 999, "sports-bottle", "bottle sports shaker water gym", ["Gym Bag"]),
    ],
    "books": [
        ("Programming Book", 299, 1999, "programming-book", "book programming coding computer science developer", ["Laptop", "Mechanical Keyboard"]),
        ("Self-Help Book", 199, 799, "selfhelp-book", "book selfhelp habits productivity mindset", ["Notebook"]),
        ("Finance Book", 249, 999, "finance-book", "book finance money investing wealth", ["Self-Help Book"]),
        ("Fiction Novel", 149, 799, "novel", "book novel fiction story reading", ["Notebook"]),
        ("Children's Storybook", 99, 599, "storybook", "book children kids story illustrated", ["Building Blocks"]),
        ("Exam Prep Guide", 199, 1499, "study-guide", "book exam preparation guide competitive study", ["Notebook", "Desk Lamp"]),
        ("Biography", 199, 899, "biography-book", "book biography memoir life story", ["Notebook"]),
        ("Cookbook", 249, 1299, "cookbook", "book cookbook recipes cooking food", ["Cookware Set"]),
        ("Science Book", 249, 999, "science-book", "book science physics space knowledge", ["Notebook"]),
        ("History Book", 249, 1199, "history-book", "book history culture heritage", ["Notebook"]),
        ("Comic Book", 99, 499, "comic-book", "book comic graphic adventure kids", ["Fiction Novel"]),
        ("Notebook", 49, 599, "notebook", "notebook stationery diary ruled writing", ["Pen Set"]),
        ("Pen Set", 49, 899, "pens", "pen set stationery writing gel ball", ["Notebook"]),
    ],
    "grocery": [
        ("Green Tea", 149, 899, "green-tea", "tea green organic drink healthy antioxidant", ["Honey"]),
        ("Coffee Powder", 149, 999, "coffee", "coffee filter powder beverage roasted", ["Dark Chocolate"]),
        ("Almonds", 299, 1999, "almonds", "almonds dryfruits nuts healthy snack", ["Peanut Butter"]),
        ("Olive Oil", 349, 1999, "olive-oil", "oil olive cooking healthy extra virgin", ["Spice Mix"]),
        ("Basmati Rice", 99, 1499, "rice", "rice basmati grain staple cooking", ["Spice Mix", "Ghee"]),
        ("Spice Mix", 49, 399, "spices", "spice masala cooking seasoning", ["Basmati Rice"]),
        ("Honey", 149, 799, "honey", "honey natural organic sweetener", ["Green Tea"]),
        ("Instant Noodles", 12, 299, "noodles", "noodles instant snack quick meal", ["Biscuits"]),
        ("Biscuits", 20, 349, "biscuits", "biscuits cookies snack tea", ["Coffee Powder"]),
        ("Dark Chocolate", 99, 899, "chocolate", "chocolate dark cocoa snack sweet", ["Coffee Powder"]),
        ("Peanut Butter", 149, 699, "peanut-butter", "peanut butter spread protein breakfast", ["Breakfast Cereal"]),
        ("Breakfast Cereal", 99, 599, "cereal", "cereal breakfast oats cornflakes", ["Peanut Butter"]),
        ("Ghee", 299, 1499, "ghee", "ghee clarified butter cooking traditional", ["Basmati Rice"]),
    ],
    "toys": [
        ("Building Blocks", 299, 4999, "building-blocks", "toy blocks kids lego creative building", ["Puzzle", "Art & Craft Kit"]),
        ("RC Car", 499, 5999, "rc-car", "toy car remote control kids rc", ["Action Figure"]),
        ("Board Game", 299, 2999, "boardgame", "game board family fun strategy toy", ["Puzzle"]),
        ("Plush Toy", 199, 2999, "teddy-bear", "toy plush teddy soft gift kids", ["Doll"]),
        ("Puzzle", 149, 1499, "jigsaw", "puzzle jigsaw kids brain toy", ["Board Game"]),
        ("Doll", 199, 2999, "doll", "doll toy girls kids playset", ["Plush Toy"]),
        ("Action Figure", 249, 3499, "action-figure", "action figure toy superhero kids collectible", ["RC Car"]),
        ("Art & Craft Kit", 199, 1999, "craft-kit", "art craft kit kids creative drawing", ["Building Blocks"]),
        ("Educational Toy", 299, 2999, "educational-toy", "educational toy learning kids stem", ["Children's Storybook"]),
        ("Musical Toy", 199, 2499, "toy-piano", "musical toy piano drum kids sound", ["Educational Toy"]),
    ],
    "automotive": [
        ("Dash Camera", 1999, 14999, "dashcam", "car dashcam camera automotive recording night vision", ["Memory Card", "Car Phone Mount"]),
        ("Bike Helmet", 699, 7999, "motorcycle-helmet", "helmet bike safety motorcycle isi", ["Bike Gloves"]),
        ("Bike Gloves", 299, 1999, "riding-gloves", "gloves bike riding safety motorcycle", ["Bike Helmet"]),
        ("Car Vacuum Cleaner", 799, 3999, "car-vacuum", "car vacuum cleaner automotive portable", ["Car Polish"]),
        ("Car Seat Cover", 999, 9999, "car-seat", "car seat cover automotive interior", ["Car Polish"]),
        ("Tyre Inflator", 999, 4999, "tyre-inflator", "tyre inflator pump air compressor car bike", ["Car Vacuum Cleaner"]),
        ("Car Phone Mount", 199, 1499, "car-phone-mount", "car phone mount holder dashboard", ["Smartphone"]),
        ("Engine Oil", 399, 3999, "engine-oil", "engine oil lubricant car bike synthetic", ["Car Polish"]),
        ("Car Polish", 199, 1499, "car-wax", "car polish wax shine cleaning", ["Car Vacuum Cleaner"]),
        ("Reverse Camera", 799, 4999, "reverse-camera", "reverse camera parking car safety", ["Dash Camera"]),
    ],
    "health": [
        ("BP Monitor", 999, 4999, "blood-pressure-monitor", "health bp monitor blood pressure medical", ["Digital Thermometer", "Pulse Oximeter"]),
        ("Whey Protein", 999, 6999, "protein-powder", "protein whey gym supplement fitness muscle", ["Dumbbell Set", "Sports Water Bottle"]),
        ("Multivitamin", 249, 1999, "vitamins", "vitamin multivitamin supplement health daily", ["Omega-3 Capsules"]),
        ("Omega-3 Capsules", 299, 1999, "fish-oil", "omega fish oil supplement heart health", ["Multivitamin"]),
        ("Weighing Scale", 499, 2999, "weighing-scale", "weighing scale fitness health body weight", ["BP Monitor"]),
        ("Digital Thermometer", 99, 999, "thermometer", "thermometer digital fever health medical", ["Pulse Oximeter"]),
        ("Glucometer", 599, 2999, "glucometer", "glucometer diabetes sugar monitor health", ["BP Monitor"]),
        ("Pulse Oximeter", 499, 2499, "pulse-oximeter", "oximeter pulse oxygen spo2 health medical", ["BP Monitor"]),
        ("Massager", 799, 9999, "massager", "massager body relaxation pain relief wellness", ["Yoga Mat"]),
        ("First Aid Kit", 199, 1999, "first-aid-kit", "first aid kit medical emergency health", ["Digital Thermometer"]),
        ("Hand Sanitizer", 49, 399, "hand-sanitizer", "sanitizer hand hygiene health", ["First Aid Kit"]),
    ],
    "jewellery": [
        ("Silver Pendant", 499, 7999, "pendant", "necklace silver pendant jewellery sterling", ["Gold-plated Earrings"]),
        ("Gold-plated Earrings", 299, 4999, "earrings", "earrings jhumka gold jewellery ethnic", ["Silver Pendant", "Bangles"]),
        ("Diamond Ring", 9999, 150000, "diamond-ring", "ring diamond gold premium jewellery solitaire", ["Silver Pendant"]),
        ("Bangles", 299, 9999, "bangles", "bangles bracelet gold ethnic jewellery festive", ["Gold-plated Earrings", "Saree"]),
        ("Chain Necklace", 599, 24999, "necklace", "necklace chain gold jewellery", ["Gold-plated Earrings"]),
        ("Anklet", 249, 3999, "anklet", "anklet payal silver jewellery ethnic", ["Bangles"]),
        ("Bracelet", 299, 5999, "bracelet", "bracelet charm silver jewellery", ["Silver Pendant"]),
        ("Pearl Set", 799, 19999, "pearl-necklace", "pearl necklace set jewellery wedding", ["Gold-plated Earrings"]),
        ("Cufflinks", 299, 3999, "cufflinks", "cufflinks men formal accessory jewellery", ["Formal Shirt"]),
        ("Nose Pin", 99, 2999, "nose-ring", "nose pin stud ethnic jewellery", ["Gold-plated Earrings"]),
    ],
}

SERIES = ["Pro", "Max", "Lite", "Neo", "Air", "Plus", "Ultra", "Prime", "Elite", "Edge", "One", "Classic",
          "Smart", "Studio", "Sport", "Core", "Nova", "Flex", "Zen", "Aero"]

COLORS = ["Black", "White", "Midnight Blue", "Silver", "Graphite Grey", "Rose Gold", "Forest Green",
          "Crimson Red", "Sky Blue", "Charcoal", "Navy", "Beige", "Olive", "Maroon"]

CATEGORY_VARIANTS = {
    "fashion": ["S", "M", "L", "XL", "XXL"],
    "beauty": ["50 ml", "100 ml", "200 ml", "Pack of 2", "Pack of 3"],
    "books": ["Paperback", "Hardcover"],
    "grocery": ["250 g", "500 g", "1 kg", "Pack of 2", "Pack of 3", "200 g"],
    "toys": ["Ages 3+", "Ages 5+", "Ages 8+", "Ages 12+"],
    "health": ["30 count", "60 count", "90 count", "Single", "Pack of 2"],
}
TYPE_VARIANTS = {
    "Smartphone": ["6GB/128GB", "8GB/128GB", "8GB/256GB", "12GB/256GB", "12GB/512GB"],
    "Laptop": ["8GB/256GB SSD", "16GB/512GB SSD", "16GB/1TB SSD", "32GB/1TB SSD"],
    "Smart TV": ["32-inch", "43-inch", "50-inch", "55-inch", "65-inch"],
    "Monitor": ["22-inch", "24-inch", "27-inch", "32-inch"],
    "Tablet": ["4GB/64GB", "6GB/128GB", "8GB/256GB"],
    "External SSD": ["256GB", "512GB", "1TB", "2TB"],
    "Memory Card": ["32GB", "64GB", "128GB", "256GB"],
    "Mattress": ["Single", "Queen", "King"],
    "Bedsheet": ["Single", "Double", "King"],
    "Curtains": ["5 ft", "7 ft", "9 ft"],
    "Sneakers": ["UK 6", "UK 7", "UK 8", "UK 9", "UK 10"],
    "Sandals": ["UK 6", "UK 7", "UK 8", "UK 9", "UK 10"],
    "Running Shoes": ["UK 6", "UK 7", "UK 8", "UK 9", "UK 10"],
    "Saree": ["Free Size"],
    "Whey Protein": ["500 g", "1 kg", "2 kg"],
    "Olive Oil": ["500 ml", "1 L", "2 L"],
    "Engine Oil": ["1 L", "3.5 L", "4 L"],
    "Almonds": ["250 g", "500 g", "1 kg"],
}

FEATURES = {
    "electronics": ["Long-lasting battery life", "1-year manufacturer warranty", "Premium build quality",
                    "Fast and reliable performance", "Sleek modern design", "Energy efficient", "Easy plug-and-play setup"],
    "mobiles": ["Fast charging support", "Durable and lightweight", "Perfect fit and finish", "Smooth everyday performance",
                "Bright vivid display", "Reliable connectivity", "1-year warranty"],
    "fashion": ["Breathable comfortable fabric", "Modern flattering fit", "Easy to wash and maintain", "Durable stitching",
                "Versatile styling for any occasion", "Soft skin-friendly material", "Colour-fast finish"],
    "home": ["Sturdy long-lasting build", "Easy to clean and maintain", "Space-saving design", "Elegant look for any room",
             "Energy efficient", "Safe and reliable materials", "Hassle-free installation"],
    "beauty": ["Dermatologically tested", "Gentle on all skin types", "Long-lasting results", "Enriched with natural extracts",
               "Cruelty-free formula", "Lightweight and non-sticky", "Paraben-free"],
    "sports": ["Built for high performance", "Lightweight and durable", "Comfortable grip and fit", "Designed for daily training",
               "Tested for heavy use", "Weather-resistant materials", "Ergonomic design"],
    "books": ["Easy to follow and well structured", "Written by experienced authors", "Clear explanations with examples",
              "Bestselling edition", "Engaging from the first page", "High-quality print"],
    "grocery": ["Farm fresh quality", "No added preservatives", "Hygienically packed", "Rich natural taste",
                "Sourced from trusted growers", "Great value pack", "Naturally rich in nutrients"],
    "toys": ["Safe non-toxic materials", "Encourages creativity and learning", "Durable and easy to clean", "Fun for hours of play",
             "Great gift for kids", "Child-safe rounded edges", "Develops motor skills"],
    "automotive": ["Easy installation", "Built for Indian road conditions", "Heavy-duty durable build", "Safety tested",
                   "Universal fit", "Weather-resistant", "Compact and practical"],
    "health": ["Clinically validated accuracy", "Easy to use at home", "Quality-tested ingredients", "Trusted by families",
               "Clear and simple readings", "Doctor-recommended routine support", "Compact and portable"],
    "jewellery": ["Elegant handcrafted finish", "Skin-friendly and tarnish-resistant", "Perfect for weddings and festivals",
                  "Lightweight and comfortable", "Gift-ready packaging", "Timeless design", "Certified quality"],
}

TYPE_FEATURES = {
    "Notebook": ["Smooth premium-quality paper", "Durable strong binding", "Ideal for students and professionals", "Neat ruled pages"],
    "Pen Set": ["Smooth ink flow", "Comfortable grip for long writing", "Smudge-free finish", "Great value pack"],
    "Whey Protein": ["High-quality protein per serving", "Mixes smoothly with no lumps", "Lab-tested purity", "Great taste"],
    "Multivitamin": ["Daily essential vitamins and minerals", "Lab-tested purity", "Easy to swallow", "Supports everyday wellness"],
    "Omega-3 Capsules": ["Daily essential fatty acids", "Lab-tested purity", "Easy to swallow", "Supports heart health"],
}

USES = ["Perfect for everyday use.", "A great gift idea.", "Top choice among customers.", "Trusted quality at a great price.",
        "Ideal for home and travel.", "Loved by thousands of happy buyers.", "Made to last."]

# --- book titles (the "brand" of a book is its publisher) ---
BOOK_SUBJECTS = {
    "Programming Book": ["Python", "JavaScript", "Java", "C++", "Rust", "Go", "SQL", "TypeScript", "Kotlin", "React", "Django",
                         "Linux", "Machine Learning", "Data Structures", "Algorithms", "Docker", "Git", "Cloud Computing"],
    "Self-Help Book": ["Habits", "Focus", "Confidence", "Mindfulness", "Productivity", "Resilience", "Leadership",
                       "Time Management", "Happiness", "Discipline", "Creativity"],
    "Finance Book": ["Investing", "Money", "Wealth", "Stock Markets", "Mutual Funds", "Retirement", "Entrepreneurship",
                     "Personal Finance", "Trading", "Real Estate"],
    "Exam Prep Guide": ["JEE", "NEET", "UPSC", "GATE", "CAT", "Banking", "SSC", "CBSE Class 10", "CBSE Class 12", "TNPSC"],
    "Cookbook": ["South Indian", "North Indian", "Healthy", "Vegan", "Baking", "Street Food", "Mediterranean",
                 "Quick & Easy", "Air Fryer", "Millet"],
    "Science Book": ["Physics", "Space", "Chemistry", "The Human Brain", "Climate", "Evolution", "Mathematics", "Robotics"],
    "History Book": ["Ancient India", "The Chola Empire", "World War II", "The Mughal Era", "The Silk Road", "Modern India",
                     "The Roman World", "The Freedom Movement"],
    "Comic Book": ["Space Pirates", "Robo Kids", "Jungle Squad", "Ninja Chef", "Cosmic Cats", "Dino Riders"],
}
BOOK_TEMPLATES = {
    "Programming Book": ["{s} for Beginners", "Mastering {s}", "{s}: The Complete Guide", "Practical {s}", "{s} in 30 Days",
                         "Advanced {s}", "The {s} Cookbook", "Effective {s}"],
    "Self-Help Book": ["The Power of {s}", "Mastering {s}", "{s} Made Simple", "Unlock Your {s}", "The Art of {s}", "{s} Every Day"],
    "Finance Book": ["Smart {s}", "{s} for Everyone", "The Beginner's Guide to {s}", "{s} Simplified", "Rich Habits: {s}"],
    "Exam Prep Guide": ["{s} Complete Study Guide", "{s} Previous Year Papers", "{s} Mock Test Series", "{s} Practice Workbook"],
    "Cookbook": ["{s} Cooking Made Easy", "The {s} Kitchen", "{s} Recipes for Every Day"],
    "Science Book": ["Wonders of {s}", "{s} Explained", "A Brief Tour of {s}", "The Story of {s}"],
    "History Book": ["A History of {s}", "{s}: Rise and Fall", "Untold Stories of {s}", "{s}: A Concise History"],
    "Comic Book": ["{s} Vol. {n}", "{s}: Origins", "{s} Adventures Vol. {n}"],
}
NOVEL_ADJ = ["Silent", "Last", "Hidden", "Crimson", "Forgotten", "Midnight", "Golden", "Broken", "Distant", "Secret", "Wandering", "Bitter"]
NOVEL_NOUN = ["River", "Garden", "Promise", "Kingdom", "Letter", "Island", "Mirror", "Harvest", "Lighthouse", "Stranger", "Monsoon", "Voyage"]
KID_ANIMAL = ["Fox", "Elephant", "Owl", "Panda", "Rabbit", "Turtle", "Monkey", "Peacock"]
KID_THING = ["Magic Tree", "Moon", "Lost Kite", "Rainbow", "Big Adventure", "Treasure Map", "Tiny Boat"]
BIO_FIRST = ["Arun", "Meera", "Kavin", "Sana", "Rohan", "Lakshmi", "Dev", "Anika", "Farhan", "Tara"]
BIO_LAST = ["Rao", "Iyer", "Menon", "Khan", "D'Souza", "Banerjee", "Nair", "Kapoor", "Reddy", "Sen"]

# user "preferences" words -> categories (used for cold-start recommendations)
PREF_MAP = {
    "technology": ["electronics", "mobiles"], "tech": ["electronics", "mobiles"], "gadgets": ["electronics"],
    "fitness": ["sports", "health"], "gym": ["sports", "health"], "productivity": ["books", "electronics"],
    "fashion": ["fashion", "jewellery"], "beauty": ["beauty"], "home": ["home"], "books": ["books"],
    "reading": ["books"], "food": ["grocery"], "kids": ["toys", "books"], "cars": ["automotive"], "health": ["health"],
}

# ---- derived lookups ----
ALL_TYPES = [(cat, *t) for cat, types in TYPES.items() for t in types]
SUBCATEGORY_TO_CATEGORY = {t[0]: cat for cat, types in TYPES.items() for t in types}
COMPLEMENTS = {t[0]: t[5] for types in TYPES.values() for t in types}


def validate():
    """Sanity-check the taxonomy (run: python -m app.taxonomy)."""
    assert abs(sum(CATEGORY_WEIGHT.values()) - 1.0) < 1e-9, "category weights must sum to 1"
    assert set(CATEGORY_WEIGHT) == set(TYPES) == set(BRANDS) == set(FEATURES), "category sets differ"
    seen = set()
    for cat, types in TYPES.items():
        for name, lo, hi, kw, tags, comps in types:
            assert name not in seen, f"duplicate subcategory {name}"
            seen.add(name)
            assert 0 < lo < hi, f"bad price band for {name}"
    for sub, comps in COMPLEMENTS.items():
        for c in comps:
            assert c in SUBCATEGORY_TO_CATEGORY, f"{sub}: unknown complement '{c}'"
    for sub in BOOK_SUBJECTS:
        assert sub in BOOK_TEMPLATES and sub in SUBCATEGORY_TO_CATEGORY
    return len(seen)


if __name__ == "__main__":
    print(f"taxonomy OK: {validate()} product types in {len(TYPES)} categories")
