import os
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_wtf.csrf import CSRFProtect
import database
from calculations import basket_total, percentage_change, decimal_value

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "local-dev-only-change-me")
CSRFProtect(app)
database.init_db()

@app.template_filter("rub")
def rub(v):
    return f"{v:,.2f}".replace(",", " ").replace(".", ",")

@app.cli.command("seed-demo")
def seed_demo_command():
    database.seed_demo()
    print("Демонстрационные данные загружены.")

@app.route("/")
def index():
    return render_template("index.html", baskets=database.get_baskets(), products=database.get_products(),
                           stores=database.get_stores(), today=date.today().isoformat())

@app.post("/product")
def product():
    try:
        database.add_product(request.form["name"].strip(), request.form["unit"])
        flash("Продукт добавлен.")
    except Exception as e: flash(f"Не удалось добавить продукт: {e}")
    return redirect(url_for("index"))

@app.post("/store")
def store():
    try:
        database.add_store(request.form["name"].strip())
        flash("Магазин добавлен.")
    except Exception as e: flash(f"Не удалось добавить магазин: {e}")
    return redirect(url_for("index"))

@app.post("/price")
def price():
    try:
        p = decimal_value(request.form["price"], "Цена")
        day = date.fromisoformat(request.form["day"]).isoformat()
        database.add_price(int(request.form["store_id"]), int(request.form["product_id"]), p, day)
        flash("Цена сохранена.")
    except Exception as e: flash(f"Ошибка ввода: {e}")
    return redirect(url_for("index"))


@app.route("/basket/new", methods=["GET", "POST"])
def basket_new():
    products = database.get_products()
    if request.method == "POST":
        try:
            items = []
            for product in products:
                raw = request.form.get(f"quantity_{product['id']}", "").strip()
                if raw:
                    quantity = decimal_value(raw, f"Количество: {product['name']}")
                    items.append((product["id"], quantity))
            database.save_basket(request.form.get("name", ""), items)
            flash("Корзина создана.")
            return redirect(url_for("index"))
        except Exception as e:
            flash(f"Не удалось сохранить корзину: {e}")
    return render_template("basket_form.html", basket=None, products=products, selected={})

@app.route("/basket/<int:basket_id>/edit", methods=["GET", "POST"])
def basket_edit(basket_id):
    basket = database.get_basket(basket_id)
    if basket is None:
        flash("Корзина не найдена.")
        return redirect(url_for("index"))
    products = database.get_products()
    if request.method == "POST":
        try:
            items = []
            for product in products:
                raw = request.form.get(f"quantity_{product['id']}", "").strip()
                if raw:
                    quantity = decimal_value(raw, f"Количество: {product['name']}")
                    items.append((product["id"], quantity))
            database.save_basket(request.form.get("name", ""), items, basket_id)
            flash("Состав корзины обновлён.")
            return redirect(url_for("index"))
        except Exception as e:
            flash(f"Не удалось обновить корзину: {e}")
    selected = {i["product_id"]: str(i["quantity"]) for i in database.basket_items(basket_id)}
    return render_template("basket_form.html", basket=basket, products=products, selected=selected)

@app.route("/compare")
def compare():
    baskets, stores = database.get_baskets(), database.get_stores()
    bid = request.args.get("basket_id", type=int) or (baskets[0]["id"] if baskets else None)
    day = request.args.get("day") or date.today().isoformat()
    rows=[]
    if bid:
        items=database.basket_items(bid)
        for store in stores:
            prices={}
            for item in items:
                rec=database.price_for(store["id"],item["product_id"],day)
                prices[item["product_id"]]=rec["price"] if rec else None
            result=basket_total([(i["product_id"],i["quantity"]) for i in items],prices)
            rows.append({"store":store["name"],**result,"missing_names":[i["name"] for i in items if i["product_id"] in result["missing"]]})
    full=[r for r in rows if r["complete"]]
    winner=min(full,key=lambda r:r["total"]) if full else None
    return render_template("compare.html", baskets=baskets, stores=stores, rows=rows, winner=winner, basket_id=bid, day=day)

@app.route("/dynamics")
def dynamics():
    baskets=database.get_baskets()
    stores=database.get_stores()
    bid=request.args.get("basket_id",type=int) or (baskets[0]["id"] if baskets else None)
    store_id=request.args.get("store_id",type=int) or (stores[0]["id"] if stores else None)
    old=request.args.get("old") or "2026-12-01"
    new=request.args.get("new") or "2026-12-19"
    result=None
    if bid and store_id:
        items=database.basket_items(bid)
        totals=[]
        for day in (old,new):
            prices={i["product_id"]:(database.price_for(store_id,i["product_id"],day)["price"] if database.price_for(store_id,i["product_id"],day) else None) for i in items}
            totals.append(basket_total([(i["product_id"],i["quantity"]) for i in items],prices))
        if all(x["complete"] for x in totals):
            a,b=totals[0]["total"],totals[1]["total"]
            result={"old":a,"new":b,"change":b-a,"pct":percentage_change(a,b)}
        else: result={"error":"Изменение нельзя рассчитать: на одной из дат отсутствуют цены."}
    return render_template("dynamics.html",baskets=baskets,stores=stores,basket_id=bid,store_id=store_id,old=old,new=new,result=result)

if __name__ == "__main__":
    app.run(host="127.0.0.1",port=5000,debug=False)
