"""Generate ~1,000 realistic, varied sample products for a RAG / vector-search demo.
Run: python generate_products.py   (deterministic: same seed -> same data)
"""
import csv, json, random
from types_spec import T

random.seed(42)

# Each category: brands, product types (with price range), features, use cases, materials/specs
CATALOG = {
    "Electronics": {
        "brands": ["Voltix", "Nuvora", "Sonique", "Pixelon", "Arcwave", "Zentro"],
        "types": {
            "Wireless Earbuds": (29, 249), "Over-Ear Headphones": (49, 399), "Bluetooth Speaker": (25, 299),
            "Smartwatch": (79, 499), "Fitness Tracker": (29, 179), "Portable Charger": (19, 89),
            "Tablet": (149, 999), "Laptop": (399, 2499), "Mechanical Keyboard": (49, 229),
            "Wireless Mouse": (15, 129), "4K Monitor": (229, 899), "Webcam": (35, 199),
            "Smart Home Hub": (49, 199), "E-Reader": (89, 279), "Action Camera": (99, 499),
        },
    },
    "Home & Kitchen": {
        "brands": ["Hearthly", "CasaNova", "Brewmaster", "Olivia & Oak", "KitchenCraft", "PureNest"],
        "types": {
            "Espresso Machine": (129, 899), "Drip Coffee Maker": (29, 199), "Air Fryer": (59, 249),
            "Blender": (39, 449), "Cast Iron Skillet": (19, 89), "Nonstick Cookware Set": (69, 399),
            "Chef's Knife": (25, 199), "Stand Mixer": (149, 549), "Electric Kettle": (25, 129),
            "Food Storage Containers": (15, 59), "Robot Vacuum": (149, 799), "Air Purifier": (79, 499),
            "Rice Cooker": (29, 199), "Cutting Board": (15, 79), "Toaster Oven": (49, 299),
        },
    },
    "Sports & Outdoors": {
        "brands": ["TrailForge", "Summitline", "AeroStride", "Kodiak Peak", "Riptide", "FlexCore"],
        "types": {
            "Hiking Backpack": (39, 249), "Camping Tent": (79, 599), "Sleeping Bag": (35, 299),
            "Yoga Mat": (19, 119), "Adjustable Dumbbells": (79, 449), "Insulated Water Bottle": (15, 49),
            "Trekking Poles": (29, 159), "Mountain Bike Helmet": (45, 249), "Resistance Bands Set": (12, 49),
            "Camping Stove": (29, 179), "Headlamp": (15, 79), "Kayak Paddle": (49, 299),
            "Foam Roller": (15, 59), "Jump Rope": (9, 39), "Rain Jacket": (49, 329),
        },
    },
    "Beauty & Personal Care": {
        "brands": ["Lumière", "Verdant Skin", "Glowell", "Aurelle", "Bare Botanica", "Dermaclear"],
        "types": {
            "Vitamin C Serum": (14, 89), "Hydrating Moisturizer": (12, 79), "Gentle Facial Cleanser": (8, 39),
            "Mineral Sunscreen SPF 50": (10, 45), "Retinol Night Cream": (19, 99), "Hair Dryer": (39, 399),
            "Electric Toothbrush": (29, 249), "Shampoo and Conditioner Set": (14, 59), "Lip Balm Set": (6, 24),
            "Clay Face Mask": (9, 49), "Beard Trimmer": (25, 129), "Eau de Parfum": (35, 189),
            "Hair Straightener": (29, 199), "Body Lotion": (8, 39), "Makeup Brush Set": (12, 89),
        },
    },
    "Clothing & Shoes": {
        "brands": ["Northwind", "Urban Thread", "Pace & Co", "Linen Lane", "Stridewell", "Halden"],
        "types": {
            "Running Shoes": (59, 199), "Leather Sneakers": (69, 229), "Merino Wool Sweater": (59, 189),
            "Slim Fit Jeans": (39, 149), "Down Puffer Jacket": (89, 399), "Linen Button-Up Shirt": (29, 99),
            "Athletic Leggings": (25, 109), "Hiking Boots": (89, 249), "Cotton Crew T-Shirt Pack": (19, 59),
            "Rain Boots": (35, 129), "Chino Pants": (35, 99), "Fleece Hoodie": (35, 119),
            "Wool Socks": (12, 34), "Casual Loafers": (59, 179), "Trench Coat": (99, 349),
        },
    },
    "Books": {
        "brands": ["Inkwell Press", "Lantern House", "Bright Page", "Meridian Books", "Owl & Quill"],
        "types": {
            "Mystery Thriller Novel": (9, 29), "Science Fiction Novel": (9, 29), "Fantasy Epic": (10, 34),
            "Personal Finance Guide": (12, 32), "Beginner's Cookbook": (15, 45), "Productivity Handbook": (12, 30),
            "Children's Picture Book": (7, 22), "History of Ancient Rome": (14, 40), "Python Programming Guide": (25, 69),
            "Mindfulness Workbook": (10, 26), "Travel Guide to Japan": (14, 35), "Biography of an Inventor": (12, 36),
            "Romance Novel": (8, 24), "Machine Learning Primer": (29, 79), "Gardening Handbook": (12, 38),
        },
    },
    "Toys & Games": {
        "brands": ["PlayNest", "BrickVerse", "Tumbletop", "WonderWorks", "Gamewright Co"],
        "types": {
            "Building Blocks Set": (19, 149), "Strategy Board Game": (24, 79), "Jigsaw Puzzle 1000 Pieces": (14, 34),
            "Remote Control Car": (29, 149), "STEM Robotics Kit": (39, 199), "Plush Teddy Bear": (12, 45),
            "Card Party Game": (12, 29), "Wooden Train Set": (29, 119), "Art and Craft Kit": (15, 49),
            "Kids Drone": (39, 129), "Dollhouse": (49, 199), "Magnetic Tiles": (25, 99),
        },
    },
    "Office Supplies": {
        "brands": ["Deskwise", "Paperloom", "Ergonix", "Scribe & Co", "WorkNest"],
        "types": {
            "Ergonomic Office Chair": (129, 699), "Standing Desk": (199, 899), "Dot Grid Notebook": (8, 29),
            "Gel Pen Set": (6, 24), "Desk Organizer": (15, 59), "Laptop Stand": (25, 99),
            "Monitor Arm": (39, 179), "Label Maker": (25, 89), "Whiteboard": (25, 149),
            "Document Shredder": (39, 249), "Desk Lamp": (25, 129), "Planner 2027": (12, 39),
        },
    },
    "Pet Supplies": {
        "brands": ["Pawsome", "Tailwise", "Furry Friends Co", "NatureBite", "WhiskerWay"],
        "types": {
            "Grain-Free Dog Food": (25, 89), "Cat Scratching Post": (19, 99), "Orthopedic Dog Bed": (39, 179),
            "Automatic Pet Feeder": (49, 169), "Interactive Cat Toy": (9, 39), "Retractable Dog Leash": (15, 49),
            "Dog Chew Toy": (8, 29), "Cat Litter Box": (19, 199), "Pet Grooming Brush": (9, 35),
            "Pet Carrier": (29, 129), "Dog Training Treats": (6, 24), "Aquarium Starter Kit": (39, 199),
        },
    },
    "Grocery & Gourmet": {
        "brands": ["Harvest Table", "Golden Grove", "Artisan Pantry", "Wild Roots", "Monsoon Spice"],
        "types": {
            "Single-Origin Coffee Beans": (12, 34), "Organic Green Tea": (6, 22), "Extra Virgin Olive Oil": (12, 39),
            "Raw Wildflower Honey": (9, 29), "Dark Chocolate Bar Pack": (8, 26), "Protein Granola": (6, 16),
            "Spice Gift Set": (19, 59), "Almond Butter": (7, 19), "Matcha Powder": (15, 45),
            "Gourmet Hot Sauce Trio": (14, 35), "Pasta Variety Pack": (9, 25), "Mixed Nuts": (9, 29),
        },
    },
}

# Approximate share of 1,000 products per category
WEIGHTS = {"Electronics": 150, "Home & Kitchen": 130, "Sports & Outdoors": 110, "Beauty & Personal Care": 100,
           "Clothing & Shoes": 120, "Books": 90, "Toys & Games": 70, "Office Supplies": 80,
           "Pet Supplies": 70, "Grocery & Gourmet": 80}

ADJECTIVES = ["Pro", "Lite", "Max", "Classic", "Essential", "Plus", "Air", "Ultra", "Mini", "Signature", "Eco", "Prime"]
COLORS = ["Black", "White", "Slate Gray", "Navy", "Forest Green", "Sand", "Rose", "Charcoal", "Ocean Blue", "Terracotta"]
NO_COLOR = {"Books", "Grocery & Gourmet"}

OPENERS = [
    "The {name} is designed for {use}, combining {f1} with {f2}.",
    "Meet the {name}: {f1} and {f2}, built for {use}.",
    "Perfect for {use}, this {ptype_l} offers {f1} and {f2}.",
    "Made for {use}, the {name} features {f1} along with {f2}.",
    "Ideal for {use}, the {name} delivers {f1} plus {f2}.",
]
CLOSERS = [
    "Reviewers often highlight {f3}.", "It also features {f3}.", "A great pick if you value {f3}.",
    "Rounded out by {f3}, it's a reliable everyday choice.", "Backed by {brand}'s reputation for quality.",
    "It also comes with {f3}.",
]
TIER = {"Lite": 0.15, "Mini": 0.2, "Essential": 0.3, "Classic": 0.45, "Eco": 0.45, "Air": 0.5,
        "Plus": 0.6, "Signature": 0.7, "Pro": 0.75, "Max": 0.8, "Ultra": 0.85, "Prime": 0.8}
BOOK_TITLES = ["The Quiet Hour", "Beyond the Horizon", "Small Steps", "The Last Lantern", "Atlas of Tomorrow",
               "Salt and Smoke", "Clear Thinking", "The Glass Garden", "Northbound", "Starfall", "Wild Seasons",
               "Deep Focus", "The Long Road Home", "Paper Moons", "First Principles", "The Hidden Door"]

def price_in(lo, hi, tier):
    p = lo + (hi - lo) * min(1, max(0, random.gauss(tier, 0.15)))
    return round(int(p) + random.choice([0.99, 0.49, 0.0, 0.99]), 2)

def make_product(pid, category):
    c = CATALOG[category]
    brand = random.choice(c["brands"])
    ptype = random.choice(list(T[category]))
    lo, hi, feats, uses = T[category][ptype]
    adj = random.choice(ADJECTIVES)
    if category == "Books":
        name = f"{random.choice(BOOK_TITLES)}: {ptype}"
        tier = random.random()
    else:
        name = f"{brand} {ptype} {adj}"
        tier = TIER[adj]
    f1, f2, f3 = random.sample(feats, 3)
    use = random.choice(uses)
    desc = random.choice(OPENERS).format(name=name, use=use, f1=f1, f2=f2, ptype_l=ptype.lower()) \
        + " " + random.choice(CLOSERS).format(f3=f3, brand=brand)
    desc = desc.replace("The The ", "The ").replace("the The ", "The ")
    tags = sorted({category.split(" ")[0].lower(), ptype.lower(), use})
    return {
        "id": f"P{pid:04d}",
        "name": name,
        "category": category,
        "subcategory": ptype,
        "brand": brand,
        "description": desc,
        "price": price_in(lo, hi, tier),
        "currency": "USD",
        "color": "" if category in NO_COLOR else random.choice(COLORS),
        "tags": tags,
        "rating": round(min(5.0, max(2.5, random.gauss(4.2, 0.45))), 1),
        "review_count": int(random.lognormvariate(5, 1.3)),
        "in_stock": random.random() > 0.08,
    }

def main():
    products, seen, pid = [], set(), 1
    for category, n in WEIGHTS.items():
        made = 0
        while made < n:
            p = make_product(pid, category)
            key = (p["name"], p["color"])
            if key in seen:
                continue  # avoid duplicate name+color combos
            seen.add(key); products.append(p); pid += 1; made += 1
    random.shuffle(products)
    with open("data/products.json", "w") as f:
        json.dump(products, f, indent=2)
    with open("data/products.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=products[0].keys())
        w.writeheader()
        for p in products:
            w.writerow({**p, "tags": "|".join(p["tags"])})
    print(f"Wrote {len(products)} products")

if __name__ == "__main__":
    main()
