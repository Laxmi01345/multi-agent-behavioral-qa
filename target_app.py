"""A tiny shop website for the QA agents to test.

Run it:  uvicorn target_app:app --port 8000
Then open http://localhost:8000
"""

from uuid import uuid4

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

app = FastAPI()

PRODUCTS = {"laptop": {"name": "Laptop", "price": 1000}, "mouse": {"name": "Mouse", "price": 25}}

# One cart per visitor, so several agents can shop at the same time without seeing each other's items.
# Each visitor is recognised by a cookie called "sid" (session id).
sessions = {}      # sid -> {"cart": {product id: quantity}, "coupon": code or None}


@app.middleware("http")
async def give_every_visitor_a_session(request: Request, call_next):
    sid = request.cookies.get("sid")
    is_new = sid not in sessions
    if is_new:
        sid = uuid4().hex
        sessions[sid] = {"cart": {}, "coupon": None}
    request.state.session = sessions[sid]
    response = await call_next(request)
    if is_new:
        response.set_cookie("sid", sid)
    return response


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


def cart_total(session: dict) -> float:
    total = 0
    for product_id, qty in session["cart"].items():
        total += PRODUCTS[product_id]["price"]
    if session["coupon"] == "SAVE10":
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
def add(request: Request, product_id: str = Form(...)):
    cart = request.state.session["cart"]
    cart[product_id] = cart.get(product_id, 0) + 1
    return RedirectResponse("/cart", status_code=303)


@app.get("/cart")
def view_cart(request: Request):
    session = request.state.session
    if not session["cart"]:
        return page("Cart", "<p>Your cart is empty.</p>")
    rows = ""
    for product_id, qty in session["cart"].items():
        p = PRODUCTS[product_id]
        rows += f"<li>{p['name']} x {qty} (${p['price']} each)</li>"
    applied = f"<p>Coupon applied: {session['coupon']} (10% off)</p>" if session["coupon"] else ""
    return page("Cart", f"""
      <ul>{rows}</ul>
      {applied}
      <p>Total: ${cart_total(session):.2f}</p>
      <form method="post" action="/coupon">
        <input name="code" placeholder="Coupon code">
        <button>Apply coupon</button>
      </form>
      <a href="/checkout">Checkout</a>
    """)


@app.post("/coupon")
def apply_coupon(request: Request, code: str = Form("")):
    if code == "SAVE10":
        request.state.session["coupon"] = code
    return RedirectResponse("/cart", status_code=303)


@app.get("/checkout")
def checkout(request: Request):
    return page("Checkout", f"""
      <p>Amount to pay: ${cart_total(request.state.session):.2f}</p>
      <form method="post" action="/pay">
        <input name="email" placeholder="Email">
        <input name="card" placeholder="Card number">
        <button>Pay</button>
      </form>
    """)


@app.post("/pay")
def pay(request: Request, email: str = Form(""), card: str = Form("")):
    session = request.state.session
    if not card:
        return page("Checkout", "<p>Error: card number is required.</p><a href='/checkout'>Back</a>")
    total = cart_total(session)
    session["cart"].clear()
    session["coupon"] = None
    return page("Order placed", f"<p>Thank you! We charged ${total:.2f}. Receipt sent to: {email}</p>")


@app.get("/reset")
def reset(request: Request):
    """Empty this visitor's cart, so every agent run starts from the same clean state."""
    request.state.session["cart"].clear()
    request.state.session["coupon"] = None
    return RedirectResponse("/", status_code=303)
