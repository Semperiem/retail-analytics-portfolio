"""
Generates realistic fake retail data for portfolio demonstration.
Simulates a mid-size retail chain (FMCG / consumer goods) operating
across Ho Chi Minh City with ~20 stores and 2 years of transaction history.
"""

import random
import math
from datetime import date, timedelta, datetime
import csv
import os

random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "raw")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ─── helpers ──────────────────────────────────────────────────────────────────

def randate(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, (end - start).days))

def w_choice(options, weights):
    total = sum(weights)
    r = random.uniform(0, total)
    cumulative = 0
    for o, w in zip(options, weights):
        cumulative += w
        if r <= cumulative:
            return o
    return options[-1]

# ─── reference data ───────────────────────────────────────────────────────────

STORE_DATA = [
    ("S01", "Nguyen Hue Flagship",  "District 1",  "Central",  "flagship",  "2020-03-15"),
    ("S02", "Le Van Sy",            "District 3",  "Central",  "standard",  "2020-08-01"),
    ("S03", "Phan Xich Long",       "Phu Nhuan",   "Central",  "standard",  "2021-01-10"),
    ("S04", "Vincom Dong Khoi",     "District 1",  "Central",  "mall",      "2021-04-20"),
    ("S05", "Aeon Tan Phu",         "Tan Phu",     "West",     "mall",      "2021-06-05"),
    ("S06", "Nguyen Thi Minh Khai", "District 3",  "Central",  "standard",  "2021-09-12"),
    ("S07", "Emart Go Vap",         "Go Vap",      "North",    "mall",      "2022-02-14"),
    ("S08", "Binh Thanh Market",    "Binh Thanh",  "North",    "standard",  "2022-05-01"),
    ("S09", "Thu Duc City",         "Thu Duc",     "East",     "standard",  "2022-07-20"),
    ("S10", "Vincom Thu Duc",       "Thu Duc",     "East",     "mall",      "2022-10-01"),
    ("S11", "Binh Duong New City",  "Binh Duong",  "North",    "standard",  "2023-01-08"),
    ("S12", "Tan Binh Airport Rd",  "Tan Binh",    "West",     "standard",  "2023-03-15"),
    ("S13", "District 7 SC Vivo",   "District 7",  "South",    "mall",      "2023-06-01"),
    ("S14", "Nha Be Township",      "Nha Be",      "South",    "standard",  "2023-09-20"),
    ("S15", "Binh Chanh Hub",       "Binh Chanh",  "South",    "standard",  "2024-01-15"),
    ("S16", "Long An Express",      "Long An",     "West",     "express",   "2024-04-01"),
    ("S17", "Cu Chi Industrial",    "Cu Chi",      "North",    "express",   "2024-06-10"),
    ("S18", "Hoc Mon Market",       "Hoc Mon",     "North",    "standard",  "2024-08-01"),
    ("S19", "District 8 Bridge",    "District 8",  "South",    "standard",  "2024-10-15"),
    ("S20", "Can Gio Coastal",      "Can Gio",     "South",    "express",   "2025-01-01"),
]

CATEGORY_PRODUCTS = {
    "Beverages": [
        ("Aqua Mineral Water 500ml",      12_000,  4_500),
        ("Aqua Mineral Water 1.5L",       18_000,  7_000),
        ("Coca-Cola 330ml Can",           15_000,  6_500),
        ("Pepsi 330ml Can",               15_000,  6_400),
        ("7UP 330ml Can",                 15_000,  6_400),
        ("Sting Energy 330ml",            18_000,  8_000),
        ("Mirinda Orange 1.5L",           25_000, 10_000),
        ("Lipton Ice Tea 450ml",          14_000,  5_500),
        ("Trà Xanh Không Độ 500ml",       14_000,  5_800),
        ("Nước Tăng Lực Number 1 330ml",  13_000,  5_200),
        ("Sữa Tươi TH True Milk 1L",      38_000, 22_000),
        ("Vinamilk Sữa Tươi 900ml",       35_000, 20_000),
        ("Yakult 65ml x5",                35_000, 18_000),
        ("Hà Nội Beer 330ml",             16_000,  7_000),
        ("Tiger Beer 330ml Can",          25_000, 11_000),
        ("Heineken 330ml Can",            28_000, 13_000),
        ("Sabeco 333 330ml Can",          16_000,  7_200),
        ("Nestlé Milo 110g Can",          22_000,  9_500),
        ("Ovaltine 160g Can",             20_000,  8_500),
    ],
    "Snacks & Confectionery": [
        ("Lays Original 57g",             22_000,  9_000),
        ("Pringles Sour Cream 165g",      75_000, 35_000),
        ("Oreo Original 137g",            35_000, 15_000),
        ("Kinh Đô Bánh Quy 200g",         28_000, 11_000),
        ("Cosy Marie 200g",               25_000, 10_000),
        ("Oishi Pillows Chocolate 150g",  22_000,  9_500),
        ("AFC Biscuit 100g",              15_000,  5_800),
        ("Kẹo Dừa Bến Tre 200g",          45_000, 20_000),
        ("Chupa Chups Lollipop x6",       30_000, 12_000),
        ("Mentos Mint Roll 37.5g",        15_000,  5_500),
        ("KitKat 4-finger 41.5g",         25_000,  9_800),
        ("Snickers 52g",                  28_000, 12_000),
        ("Bounty 57g",                    25_000, 10_500),
        ("Pocky Chocolate 47g",           28_000, 11_500),
        ("Bánh Trung Thu Kinh Đô 150g",   55_000, 28_000),
    ],
    "Personal Care": [
        ("Lifebuoy Hand Wash 250ml",      45_000, 20_000),
        ("Dove Body Wash 500ml",          95_000, 48_000),
        ("Head & Shoulders 315ml",        85_000, 40_000),
        ("Pantene Shampoo 480ml",         95_000, 45_000),
        ("Sunsilk Shampoo 450ml",         85_000, 38_000),
        ("Colgate Total 175g",            45_000, 19_000),
        ("Close Up Toothpaste 230g",      38_000, 16_000),
        ("Oral-B Toothbrush Soft",        35_000, 14_000),
        ("P/S Charcoal Toothpaste 180g",  35_000, 14_500),
        ("Nivea Men Face Wash 100ml",     65_000, 30_000),
        ("Hazeline Whitening Cream 50g",  55_000, 22_000),
        ("Vaseline Intensive Care 200ml", 75_000, 33_000),
        ("Comfort Fabric Softener 1.8L",  85_000, 38_000),
        ("Omo Matic Detergent 3kg",      175_000, 85_000),
        ("Sunlight Dishwash 750ml",       45_000, 19_000),
        ("Vim Cleaning Spray 500ml",      42_000, 18_000),
    ],
    "Household & Grocery": [
        ("Maggi Seasoning Sauce 500ml",   28_000, 12_000),
        ("Knorr Chicken Broth Powder 1kg",68_000, 32_000),
        ("Chin-su Fish Sauce 500ml",      32_000, 14_000),
        ("Masan Fish Sauce 1L",           38_000, 17_000),
        ("Nestlé Magi Noodles x5",        25_000,  9_500),
        ("Hảo Hảo Instant Noodle x5",    22_000,  8_500),
        ("Acecook Phở Bò Instant",        15_000,  5_800),
        ("Uncle Ben's Rice 2kg",          85_000, 42_000),
        ("ST25 Premium Rice 5kg",        175_000, 95_000),
        ("Sunflower Oil Cái Lân 2L",      85_000, 42_000),
        ("Neptune Cooking Oil 1L",        48_000, 22_000),
        ("Masan Sugar 1kg",               22_000,  9_000),
        ("Vĩnh Hảo Salt 1kg",            12_000,  4_200),
        ("Vinacafé 3-in-1 20pk",         42_000, 18_500),
        ("Nescafé Gold 200g",            135_000, 65_000),
        ("Trung Nguyên G7 3-in-1 18pk",  48_000, 22_000),
    ],
    "Fresh & Chilled": [
        ("Yogurt Vinamilk 100g",          12_000,  5_200),
        ("Phô Mai Con Bò Cười 8pcs",      48_000, 22_000),
        ("Trứng Gà Sạch Ba Huân 10pcs",   45_000, 28_000),
        ("Xúc Xích Đức Việt 500g",        85_000, 48_000),
        ("Ba Chỉ Heo Fresh 500g",        105_000, 72_000),
        ("Cá Phi Lê Đông Lạnh 500g",      95_000, 60_000),
        ("Tôm Sú Đông Lạnh 500g",        155_000,105_000),
        ("Rau Muống Hữu Cơ 300g",         18_000, 10_000),
        ("Cà Chua Cherry 250g",           28_000, 15_000),
        ("Bơ 034 1kg",                    65_000, 42_000),
    ],
}

FIRST_NAMES = ["Minh","Anh","Hoa","Lan","Tuan","Linh","Duc","Thu","Khanh","Phuong",
               "Nam","Huong","Long","Mai","Hung","Yen","Thi","Van","Bao","Khoa",
               "Ngan","Dung","Trang","Ha","Son","Hieu","Cuong","Thao","Diep","Vinh"]
LAST_NAMES  = ["Nguyen","Tran","Le","Pham","Hoang","Phan","Vu","Dang","Bui","Do",
               "Ho","Ngo","Duong","Ly","Trinh","Dinh","Truong","Vo","Chau","Lam"]
GENDERS = ["M","F","F","M","M","F"]  # slightly more F for FMCG
SEGMENTS = ["Gold","Silver","Bronze","New"]
SEG_WEIGHTS = [0.10, 0.25, 0.40, 0.25]
PAYMENT = ["Cash","Card","E-Wallet","QR Code"]
PAY_W  = [0.25, 0.30, 0.25, 0.20]
CHANNELS = ["In-Store","Online","App"]
CHAN_W = [0.65, 0.20, 0.15]


def make_stores():
    rows = []
    for s in STORE_DATA:
        rows.append({
            "store_id":    s[0],
            "store_name":  s[1],
            "district":    s[2],
            "region":      s[3],
            "store_type":  s[4],
            "opened_date": s[5],
            "is_active":   1,
            "floor_area_sqm": random.choice([120,180,250,350,500,800,1200]),
            "staff_count": random.randint(8, 45),
        })
    return rows


def make_products():
    rows = []
    pid = 1
    for cat, items in CATEGORY_PRODUCTS.items():
        for name, price, cost in items:
            rows.append({
                "product_id":    f"P{pid:04d}",
                "product_name":  name,
                "category":      cat,
                "base_price_vnd": price,
                "cost_price_vnd": cost,
                "margin_pct":    round((price - cost) / price * 100, 1),
                "unit":          "unit",
                "shelf_life_days": random.choice([90, 180, 365, 730]),
                "is_active":     1,
                "min_stock_level": random.randint(20, 100),
                "reorder_point":   random.randint(50, 200),
            })
            pid += 1
    return rows


def make_customers(n=800):
    rows = []
    reg_start = date(2022, 1, 1)
    reg_end   = date(2025, 12, 31)
    for i in range(1, n + 1):
        gender  = random.choice(GENDERS)
        segment = w_choice(SEGMENTS, SEG_WEIGHTS)
        birth   = randate(date(1975, 1, 1), date(2003, 12, 31))
        reg     = randate(reg_start, reg_end)
        fn      = random.choice(FIRST_NAMES)
        ln      = random.choice(LAST_NAMES)
        rows.append({
            "customer_id":        f"C{i:05d}",
            "full_name":          f"{ln} {fn}",
            "gender":             gender,
            "birth_date":         birth.isoformat(),
            "email":              f"{fn.lower()}.{ln.lower()}{i}@example.com",
            "phone":              f"09{random.randint(10000000,99999999)}",
            "city":               "Ho Chi Minh City",
            "district":           random.choice([s[2] for s in STORE_DATA]),
            "segment":            segment,
            "registration_date":  reg.isoformat(),
            "loyalty_points":     random.randint(0, 50000),
            "is_active":          1 if random.random() > 0.08 else 0,
        })
    return rows


def make_promotions():
    rows = [
        ("PR001","Tet 2024 Mega Sale",      "0.15","2024-01-28","2024-02-14","all",    1),
        ("PR002","Valentine Sweets",        "0.10","2024-02-10","2024-02-14","Snacks & Confectionery",1),
        ("PR003","Summer Hydration",        "0.12","2024-05-01","2024-05-31","Beverages",1),
        ("PR004","Mid-Year Clearance",      "0.20","2024-06-15","2024-06-30","all",    1),
        ("PR005","Back-to-School",          "0.08","2024-08-01","2024-08-31","Personal Care",1),
        ("PR006","National Day Bundle",     "0.15","2024-09-01","2024-09-04","all",    1),
        ("PR007","Q4 Gold Member Bonus",    "0.10","2024-10-01","2024-12-31","all",    1),
        ("PR008","Black Friday Flash",      "0.25","2024-11-29","2024-11-30","all",    1),
        ("PR009","12-12 Super Sale",        "0.18","2024-12-12","2024-12-12","all",    1),
        ("PR010","Christmas & New Year",    "0.15","2024-12-24","2025-01-01","all",    1),
        ("PR011","Tet 2025 Grand Sale",     "0.18","2025-01-20","2025-02-08","all",    1),
        ("PR012","Women's Day Skincare",    "0.15","2025-03-06","2025-03-08","Personal Care",1),
        ("PR013","Summer Refresh 2025",     "0.12","2025-05-01","2025-05-31","Beverages",1),
        ("PR014","Mid-Year 2025",           "0.20","2025-06-15","2025-06-30","all",    1),
        ("PR015","Flash Deal Sep 2025",     "0.10","2025-09-01","2025-09-07","all",    1),
        ("PR016","Q4 2025 Gold Rewards",    "0.10","2025-10-01","2025-12-31","all",    1),
        ("PR017","11-11 Singles Day",       "0.22","2025-11-11","2025-11-11","all",    1),
        ("PR018","Black Friday 2025",       "0.25","2025-11-28","2025-11-29","all",    1),
        ("PR019","12-12 Mega 2025",         "0.20","2025-12-12","2025-12-12","all",    1),
        ("PR020","Xmas Year-End 2025",      "0.15","2025-12-24","2025-12-31","all",    1),
    ]
    return [{"promo_id":r[0],"promo_name":r[1],"discount_rate":r[2],"start_date":r[3],
             "end_date":r[4],"applicable_category":r[5],"is_active":r[6]} for r in rows]


def promo_for(order_date: date, category: str, promos: list) -> tuple:
    """Return (promo_id, discount_rate) or (None, 0)."""
    applicable = [p for p in promos
                  if date.fromisoformat(p["start_date"]) <= order_date <= date.fromisoformat(p["end_date"])
                  and (p["applicable_category"] == "all" or p["applicable_category"] == category)]
    if not applicable:
        return None, 0.0
    chosen = random.choice(applicable)
    return chosen["promo_id"], float(chosen["discount_rate"])


def make_orders_and_items(customers, products, stores, promos, n_orders=25_000):
    start = date(2024, 1, 1)
    end   = date(2025, 12, 31)

    # segment → purchase frequency multiplier
    seg_freq = {"Gold": 3.0, "Silver": 1.8, "Bronze": 1.0, "New": 0.5}
    prod_by_cat = {}
    for p in products:
        prod_by_cat.setdefault(p["category"], []).append(p)

    orders, items = [], []
    order_id = 1
    item_id  = 1

    active_customers = [c for c in customers if c["is_active"] == 1]

    for _ in range(n_orders):
        cust  = random.choice(active_customers)
        store = random.choice(stores)
        odate = randate(start, end)

        # seasonal sales boost
        month = odate.month
        seasonal = 1.0
        if month in (1, 2):   seasonal = 1.6   # Tet
        elif month in (11, 12): seasonal = 1.4
        elif month in (6, 7):   seasonal = 0.85

        channel = w_choice(CHANNELS, CHAN_W)
        payment = w_choice(PAYMENT, PAY_W)

        # number of line items in basket (1-8)
        basket_size = max(1, int(random.gauss(3, 1.5)))
        basket_size = min(basket_size, 8)

        # pick basket categories (weighted)
        cat_options = list(CATEGORY_PRODUCTS.keys())
        cat_weights = [0.22, 0.18, 0.20, 0.25, 0.15]
        basket_cats = [w_choice(cat_options, cat_weights) for _ in range(basket_size)]

        order_total    = 0.0
        order_discount = 0.0
        order_items    = []

        for cat in basket_cats:
            prod  = random.choice(prod_by_cat[cat])
            qty   = random.choices([1, 2, 3, 4, 5, 6], weights=[40,25,15,10,6,4])[0]
            unit_price = prod["base_price_vnd"]
            promo_id, disc_rate = promo_for(odate, cat, promos)

            # Gold members get extra loyalty discount
            if cust["segment"] == "Gold" and not promo_id:
                disc_rate = 0.05
                promo_id = "LOYALTY"

            line_discount = round(unit_price * qty * disc_rate)
            line_total    = unit_price * qty - line_discount
            order_total    += line_total
            order_discount += line_discount

            order_items.append({
                "item_id":          f"I{item_id:07d}",
                "product_id":       prod["product_id"],
                "product_name":     prod["product_name"],
                "category":         cat,
                "quantity":         qty,
                "unit_price_vnd":   unit_price,
                "discount_amount_vnd": line_discount,
                "line_total_vnd":   line_total,
                "promo_id":         promo_id or "",
            })
            item_id += 1

        status = w_choice(["completed","completed","completed","returned","cancelled"],
                          [85, 5, 5, 3, 2])

        orders.append({
            "order_id":           f"O{order_id:07d}",
            "customer_id":        cust["customer_id"],
            "store_id":           store["store_id"],
            "order_date":         odate.isoformat(),
            "order_month":        odate.strftime("%Y-%m"),
            "channel":            channel,
            "payment_method":     payment,
            "gross_amount_vnd":   round(order_total + order_discount),
            "discount_amount_vnd":round(order_discount),
            "net_amount_vnd":     round(order_total),
            "item_count":         basket_size,
            "status":             status,
        })

        for it in order_items:
            it["order_id"]   = f"O{order_id:07d}"
            it["order_date"] = odate.isoformat()
            it["store_id"]   = store["store_id"]
            it["status"]     = status
            items.append(it)

        order_id += 1

    return orders, items


def make_inventory(products, stores):
    rows = []
    snap_date = date(2026, 4, 1)
    for store in stores:
        for prod in products:
            on_hand   = random.randint(0, 500)
            on_order  = random.randint(0, 200) if on_hand < prod["reorder_point"] else 0
            days_cover= round(on_hand / max(random.randint(5, 30), 1), 1)
            rows.append({
                "snapshot_date":    snap_date.isoformat(),
                "store_id":         store["store_id"],
                "product_id":       prod["product_id"],
                "product_name":     prod["product_name"],
                "category":         prod["category"],
                "on_hand_units":    on_hand,
                "on_order_units":   on_order,
                "days_cover":       days_cover,
                "reorder_point":    prod["reorder_point"],
                "min_stock_level":  prod["min_stock_level"],
                "is_below_reorder": 1 if on_hand < prod["reorder_point"] else 0,
                "is_out_of_stock":  1 if on_hand == 0 else 0,
                "cost_price_vnd":   prod["cost_price_vnd"],
                "stock_value_vnd":  on_hand * prod["cost_price_vnd"],
            })
    return rows


def write_csv(path, rows, fieldnames=None):
    if not rows:
        return
    fieldnames = fieldnames or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"  wrote {len(rows):,} rows → {os.path.relpath(path)}")


if __name__ == "__main__":
    print("Generating fake retail data …")

    stores    = make_stores()
    products  = make_products()
    customers = make_customers(800)
    promos    = make_promotions()
    orders, items = make_orders_and_items(customers, products, stores, promos, n_orders=25_000)
    inventory = make_inventory(products, stores)

    write_csv(f"{OUTPUT_DIR}/stores.csv",    stores)
    write_csv(f"{OUTPUT_DIR}/products.csv",  products)
    write_csv(f"{OUTPUT_DIR}/customers.csv", customers)
    write_csv(f"{OUTPUT_DIR}/promotions.csv",promos)
    write_csv(f"{OUTPUT_DIR}/orders.csv",    orders)
    write_csv(f"{OUTPUT_DIR}/order_items.csv", items)
    write_csv(f"{OUTPUT_DIR}/inventory_snapshot.csv", inventory)

    print("Done.")
