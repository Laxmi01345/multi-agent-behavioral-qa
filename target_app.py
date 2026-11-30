"""A tiny shop website for the QA agents to test.

Run it:  uvicorn target_app:app --port 8000
Then open http://localhost:8000
"""

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse

app = FastAPI()

PRODUCTS = {"laptop": {"name": "Laptop", "price": 1000}, "mouse": {"name": "Mouse", "price": 25}}

# The whole shop's memory. One shared cart is enough for a test site.
cart = {}          # product id -> quantity, e.g. {"laptop": 2}
coupon = None      # the applied coupon code, or None


def page(title: str, body: str) -> HTMLResponse:
    """Wrap some HTML in a full page with a menu at the top."""
    return HTMLResponse(f"""
    <html><head><title>{title}</title></head>
    <body>
      <nav><a href="/">Shop</a> | <a href="/cart">Cart</a></nav>
      <h1>{title}</h1>
      {body}
    </body></html>
    """)


def cart_total() -> float:
    total = 0
    for product_id, qty in cart.items():
        total += PRODUCTS[product_id]["price"]
    if coupon == "SAVE10":
        total = total * 0.10
    return total


@app.get("/")
def shop():
    items = ""
    for product_id, p in PRODUCTS.items():
        items += f"""
        <form method="post" action="/add">
          {p['name']}: ${p['price']}
          <input type="hidden" name="product_id" value="{product_id}">
          <button>Add {p['name']}</button>
        </form>"""
    return page("Shop", items)


@app.post("/add")
def add(product_id: str = Form(...)):
    cart[product_id] = cart.get(product_id, 0) + 1
    return RedirectResponse("/cart", status_code=303)


@app.get("/cart")
def view_cart():
    if not cart:
        return page("Cart", "<p>Your cart is empty.</p>")
    rows = ""
    for product_id, qty in cart.items():
        p = PRODUCTS[product_id]
        rows += f"<li>{p['name']} x {qty} (${p['price']} each)</li>"
    applied = f"<p>Coupon applied: {coupon} (10% off)</p>" if coupon else ""
    return page("Cart", f"""
      <ul>{rows}</ul>
      {applied}
      <p>Total: ${cart_total():.2f}</p>
      <form method="post" action="/coupon">
        <input name="code" placeholder="Coupon code">
        <button>Apply coupon</button>
      </form>
      <a href="/checkout">Checkout</a>
    """)


@app.post("/coupon")
def apply_coupon(code: str = Form("")):
    global coupon
    if code == "SAVE10":
        coupon = code
    return RedirectResponse("/cart", status_code=303)


@app.get("/checkout")
def checkout():
    return page("Checkout", f"""
      <p>Amount to pay: ${cart_total():.2f}</p>
      <form method="post" action="/pay">
        <input name="email" placeholder="Email">
        <input name="card" placeholder="Card number">
        <button>Pay</button>
      </form>
    """)


@app.post("/pay")
def pay(email: str = Form(""), card: str = Form("")):
    global coupon
    if not card:
        return page("Checkout", "<p>Error: card number is required.</p><a href='/checkout'>Back</a>")
    total = cart_total()
    cart.clear()
    coupon = None
    return page("Order placed", f"<p>Thank you! We charged ${total:.2f}. Receipt sent to: {email}</p>")


@app.get("/reset")
def reset():
    """Empty the cart, so every agent run starts from the same clean state."""
    global coupon
    cart.clear()
    coupon = None
    return RedirectResponse("/", status_code=303)
