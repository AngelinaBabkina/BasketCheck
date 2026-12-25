import sqlite3
from pathlib import Path
from datetime import date

DB_PATH = Path(__file__).parent / "instance" / "basketcheck.db"

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS products(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, unit TEXT NOT NULL CHECK(unit IN ('кг','л','шт.')));
        CREATE TABLE IF NOT EXISTS stores(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
        CREATE TABLE IF NOT EXISTS baskets(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
        CREATE TABLE IF NOT EXISTS basket_items(
          id INTEGER PRIMARY KEY, basket_id INTEGER NOT NULL REFERENCES baskets(id) ON DELETE CASCADE,
          product_id INTEGER NOT NULL REFERENCES products(id), quantity TEXT NOT NULL CHECK(CAST(quantity AS REAL)>0),
          UNIQUE(basket_id, product_id));
        CREATE TABLE IF NOT EXISTS prices(
          id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL REFERENCES stores(id),
          product_id INTEGER NOT NULL REFERENCES products(id), price TEXT NOT NULL CHECK(CAST(price AS REAL)>0),
          price_date TEXT NOT NULL, UNIQUE(store_id, product_id, price_date));
        """)

def seed_demo():
    init_db()
    products = [("Картофель","кг"),("Молоко","л"),("Хлеб","шт."),("Яйца","шт."),
    ("Курица","кг"),("Рис","кг"),("Яблоки","кг"),("Сахар","кг"),("Масло","л"),("Творог","кг")]
    stores = ["Магазин Северный","Универсам Центральный","Маркет у дома"]
    with connect() as con:
        for n,u in products: con.execute("INSERT OR IGNORE INTO products(name,unit) VALUES (?,?)",(n,u))
        for n in stores: con.execute("INSERT OR IGNORE INTO stores(name) VALUES (?)",(n,))
        con.execute("INSERT OR IGNORE INTO baskets(name) VALUES ('Базовая учебная корзина')")
        basket = con.execute("SELECT id FROM baskets WHERE name=?",("Базовая учебная корзина",)).fetchone()["id"]
        quantities = [("Картофель","2"),("Молоко","1"),("Хлеб","1"),("Яйца","10")]
        for n,q in quantities:
            pid=con.execute("SELECT id FROM products WHERE name=?",(n,)).fetchone()["id"]
            con.execute("INSERT OR IGNORE INTO basket_items(basket_id,product_id,quantity) VALUES (?,?,?)",(basket,pid,q))
        price_rows = [
        ("Магазин Северный","Картофель",80,"2026-12-01"),("Магазин Северный","Молоко",100,"2026-12-01"),("Магазин Северный","Хлеб",50,"2026-12-01"),("Магазин Северный","Яйца",12,"2026-12-01"),
        ("Универсам Центральный","Картофель",85,"2026-12-01"),("Универсам Центральный","Молоко",95,"2026-12-01"),("Универсам Центральный","Хлеб",48,"2026-12-01"),("Универсам Центральный","Яйца",13,"2026-12-01"),
        ("Маркет у дома","Картофель",78,"2026-12-01"),("Маркет у дома","Хлеб",55,"2026-12-01"),("Маркет у дома","Яйца",14,"2026-12-01"),
        ]
        for day,mult in [("2026-12-01",1),("2026-12-10",1.05),("2026-12-19",1.10)]:
            for s,p,price,_ in price_rows:
                con.execute("INSERT OR IGNORE INTO prices(store_id,product_id,price,price_date) VALUES ((SELECT id FROM stores WHERE name=?),(SELECT id FROM products WHERE name=?),?,?)",(s,p,str(round(price*mult,2)),day))

def get_products():
    with connect() as c: return c.execute("SELECT * FROM products ORDER BY name").fetchall()
def get_stores():
    with connect() as c: return c.execute("SELECT * FROM stores ORDER BY name").fetchall()
def get_baskets():
    with connect() as c: return c.execute("SELECT * FROM baskets ORDER BY name").fetchall()
def basket_items(basket_id):
    with connect() as c:
        return c.execute("""SELECT bi.product_id,bi.quantity,p.name,p.unit FROM basket_items bi JOIN products p ON p.id=bi.product_id WHERE bi.basket_id=? ORDER BY p.name""",(basket_id,)).fetchall()
def price_for(store_id, product_id, day):
    with connect() as c:
        return c.execute("""SELECT price FROM prices WHERE store_id=? AND product_id=? AND price_date<=? ORDER BY price_date DESC,id DESC LIMIT 1""",(store_id,product_id,day)).fetchone()
def add_price(store_id, product_id, price, day):
    with connect() as c:
        c.execute("INSERT INTO prices(store_id,product_id,price,price_date) VALUES (?,?,?,?)",(store_id,product_id,str(price),day))
def add_product(name, unit):
    with connect() as c: c.execute("INSERT INTO products(name,unit) VALUES (?,?)",(name,unit))
def add_store(name):
    with connect() as c: c.execute("INSERT INTO stores(name) VALUES (?)",(name,))


def save_basket(name, items, basket_id=None):
    """Create or replace a basket and its product quantities."""
    name = name.strip()
    if not name:
        raise ValueError("Название корзины не может быть пустым.")
    if not items:
        raise ValueError("Добавьте хотя бы один продукт в корзину.")
    with connect() as c:
        if basket_id is None:
            cur = c.execute("INSERT INTO baskets(name) VALUES (?)", (name,))
            basket_id = cur.lastrowid
        else:
            c.execute("UPDATE baskets SET name=? WHERE id=?", (name, basket_id))
            c.execute("DELETE FROM basket_items WHERE basket_id=?", (basket_id,))
        for product_id, quantity in items:
            c.execute("INSERT INTO basket_items(basket_id,product_id,quantity) VALUES (?,?,?)",
                      (basket_id, product_id, str(quantity)))
    return basket_id


def get_basket(basket_id):
    with connect() as c:
        return c.execute("SELECT * FROM baskets WHERE id=?", (basket_id,)).fetchone()
