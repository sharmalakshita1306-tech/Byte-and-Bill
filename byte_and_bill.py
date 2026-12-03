"""
BYTE & BILL - Canteen Order and Billing System
Terminal-based Python project | No external libraries required

Customer side : view menu, place order, track order
Admin side    : password protected (menu/stock, orders, reports, feedback)
"""

import csv
import os
import re
import sys
from datetime import datetime

# Admin password is typed with normal input() so it is visible on screen
# (getpass hides typing, which made it look like nothing was being entered).

# ----------------------------------------------------------------------------
#  SETTINGS
# ----------------------------------------------------------------------------
MENU_FILE = "menu.csv"
ORDERS_FILE = "orders.csv"
CUSTOMERS_FILE = "customers.csv"
FEEDBACK_FILE = "feedback.csv"

ADMIN_PASSWORD = "admin123"   # change this before final submission if you like
DISCOUNT_LIMIT = 500          # discount applies when bill is ABOVE this amount
DISCOUNT_RATE = 0.10          # 10 %
LOW_STOCK = 5                 # "Only few left" warning
POINTS_PER_100 = 5            # loyalty points per Rs. 100 spent
WIDTH = 62

MENU_FIELDS = ["item_id", "name", "price", "available", "stock"]
ORDER_FIELDS = ["order_id", "date_time", "customer_name", "phone", "order_type",
                "items", "subtotal", "discount", "total", "payment_mode", "status"]
CUSTOMER_FIELDS = ["phone", "name", "loyalty_points"]
FEEDBACK_FIELDS = ["order_id", "customer_name", "rating", "feedback"]

STATUS_FLOW = ["Placed", "Preparing", "Ready", "Completed"]

# ----------------------------------------------------------------------------
#  DISPLAY  (plain black & white)
# ----------------------------------------------------------------------------
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def paint(text, *styles):
    """Colours are switched off - text is shown as it is."""
    return str(text)


# ----------------------------------------------------------------------------
#  SMALL UI HELPERS
# ----------------------------------------------------------------------------
def ask(text):
    return input(paint("  > ", "cyan", "bold") + text).strip()


def info(text):
    print(paint("  i  ", "cyan", "bold") + text)


def good(text):
    print(paint("  OK ", "green", "bold") + paint(text, "green"))


def warn(text):
    print(paint("  !  ", "yellow", "bold") + paint(text, "yellow"))


def bad(text):
    print(paint("  X  ", "red", "bold") + paint(text, "red"))


def section(text, color="cyan"):
    print()
    print(paint("╔" + "═" * (WIDTH - 2) + "╗", color))
    print(paint("║", color) + paint(text.center(WIDTH - 2), "bold", "white") + paint("║", color))
    print(paint("╚" + "═" * (WIDTH - 2) + "╝", color))


def table(headers, widths, rows, aligns=None):
    """Draw a box table. A cell can be 'text' or ('text', style, style...)."""
    aligns = aligns or "l" * len(widths)

    def border(left, mid, right):
        return paint(left + mid.join("─" * (w + 2) for w in widths) + right, "grey")

    def fmt(cells, header=False):
        bar = paint("│", "grey")
        parts = []
        for cell, w, a in zip(cells, widths, aligns):
            styles = ("bold", "cyan") if header else ()
            if isinstance(cell, tuple):
                cell, styles = cell[0], cell[1:]
            text = str(cell)
            if len(text) > w:
                text = text[:w - 1] + "…"
            text = text.rjust(w) if a == "r" else text.center(w) if a == "c" else text.ljust(w)
            parts.append(" " + paint(text, *styles) + " ")
        return bar + bar.join(parts) + bar

    print(border("┌", "┬", "┐"))
    print(fmt(headers, header=True))
    print(border("├", "┼", "┤"))
    for row in rows:
        print(fmt(row))
    print(border("└", "┴", "┘"))


def box_line(left="", right="", style=(), color="cyan"):
    inner = WIDTH - 4
    gap = max(1, inner - len(left) - len(right))
    text = left + " " * gap + right
    return paint("║", color) + " " + paint(text[:inner].ljust(inner), *style) + " " + paint("║", color)


def box_sep(color="cyan"):
    return paint("╟" + "─" * (WIDTH - 2) + "╢", color)


# ----------------------------------------------------------------------------
#  WELCOME SCREEN
# ----------------------------------------------------------------------------
GLYPHS = {
    "B": ["████ ", "█   █", "████ ", "█   █", "████ "],
    "Y": ["█   █", "█   █", " ███ ", "  █  ", "  █  "],
    "T": ["█████", "  █  ", "  █  ", "  █  ", "  █  "],
    "E": ["█████", "█    ", "████ ", "█    ", "█████"],
    "I": ["█████", "  █  ", "  █  ", "  █  ", "█████"],
    "L": ["█    ", "█    ", "█    ", "█    ", "█████"],
    "&": [" ██  ", "█  █ ", " ██  ", "█  ██", " ██ █"],
}


def print_welcome():
    words = [("BYTE", "cyan"), ("&", "yellow"), ("BILL", "green")]
    print()
    print(paint("═" * WIDTH, "magenta"))
    print()
    for r in range(5):
        plain = "  ".join(" ".join(GLYPHS[ch][r] for ch in w) for w, _ in words)
        pad = " " * ((WIDTH - len(plain)) // 2)
        colored = "  ".join(paint(" ".join(GLYPHS[ch][r] for ch in w), "bold", c) for w, c in words)
        print(pad + colored)
    print()
    print(paint("CANTEEN ORDERING & BILLING SYSTEM".center(WIDTH), "bold", "white"))
    print(paint("Your Cravings, Our Code!".center(WIDTH), "yellow"))
    print()
    print(paint("═" * WIDTH, "magenta"))
    print(paint("Welcome to BYTE & BILL".center(WIDTH), "bold", "green"))
    print(paint("═" * WIDTH, "magenta"))


# ----------------------------------------------------------------------------
#  CSV HANDLING
# ----------------------------------------------------------------------------
def ensure_csv(filename, fields, default_rows=None):
    """Create missing CSV; upgrade old CSV files (add / remove columns, fix stock)."""
    if not os.path.exists(filename):
        with open(filename, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            if default_rows:
                writer.writerows(default_rows)
        return

    with open(filename, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        old_fields = reader.fieldnames or []
        rows = list(reader)

    rewrite = old_fields != fields          # also removes retired columns (e.g. dob)
    for row in rows:
        if filename == MENU_FILE:
            if not (row.get("stock") or "").strip():
                row["stock"] = "20"
                rewrite = True
            if not (row.get("available") or "").strip():
                row["available"] = "yes"
                rewrite = True
    if rewrite:
        with open(filename, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows({f: row.get(f, "") for f in fields} for row in rows)


def initialize_files():
    menu_defaults = [
        {"item_id": "1", "name": "Veg Sandwich", "price": "60", "available": "yes", "stock": "30"},
        {"item_id": "2", "name": "Paneer Roll", "price": "90", "available": "yes", "stock": "25"},
        {"item_id": "3", "name": "Masala Dosa", "price": "80", "available": "yes", "stock": "20"},
        {"item_id": "4", "name": "Veg Burger", "price": "100", "available": "yes", "stock": "20"},
        {"item_id": "5", "name": "Cold Coffee", "price": "70", "available": "yes", "stock": "30"},
        {"item_id": "6", "name": "Tea", "price": "20", "available": "yes", "stock": "50"},
    ]
    ensure_csv(MENU_FILE, MENU_FIELDS, menu_defaults)
    ensure_csv(ORDERS_FILE, ORDER_FIELDS)
    ensure_csv(CUSTOMERS_FILE, CUSTOMER_FIELDS)
    ensure_csv(FEEDBACK_FILE, FEEDBACK_FIELDS)


def load_csv(filename):
    with open(filename, "r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def save_csv(filename, fields, rows):
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def load_menu():
    return load_csv(MENU_FILE)


def save_menu(menu):
    save_csv(MENU_FILE, MENU_FIELDS, menu)


def stock_of(item):
    try:
        return int(item["stock"])
    except (ValueError, TypeError, KeyError):
        return 0


# ----------------------------------------------------------------------------
#  MENU DISPLAY
# ----------------------------------------------------------------------------
def display_menu():
    menu = load_menu()
    section("TODAY'S MENU", "yellow")
    rows = []
    for item in menu:
        stock = stock_of(item)
        if item["available"].lower() != "yes" or stock <= 0:
            status = ("Sold out", "red")
        elif stock <= LOW_STOCK:
            status = ("Few left", "yellow")
        else:
            status = ("Available", "green")
        rows.append([(item["item_id"], "bold", "yellow"), (item["name"], "bold", "white"),
                     f"Rs. {float(item['price']):.2f}", str(stock), status])
    table(["ID", "ITEM", "PRICE", "STOCK", "STATUS"], [3, 22, 11, 6, 10], rows, "cllcc")
    info(f"Order above Rs. {DISCOUNT_LIMIT} and get {int(DISCOUNT_RATE * 100)}% OFF automatically!")


# ----------------------------------------------------------------------------
#  CUSTOMER DETAILS
# ----------------------------------------------------------------------------
def clean_phone(text):
    digits = re.sub(r"\D", "", text)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if len(digits) == 10 else None


def mask_phone(phone):
    return "XXXXXX" + phone[-4:] if len(phone) >= 4 else phone


def parse_order_type(text):
    """Accepts: 1 / d / dine in / dine-in / Dine-In  and  2 / t / take away / takeaway."""
    t = re.sub(r"[^a-z0-9]", "", text.lower())
    if t in ("1", "d") or t.startswith("din"):
        return "Dine-in"
    if t in ("2", "t") or t.startswith("take") or t.startswith("tk"):
        return "Takeaway"
    return None


def get_customer_details():
    section("CUSTOMER DETAILS")
    name = ask("Customer name          : ")
    while not name:
        bad("Name cannot be empty.")
        name = ask("Customer name          : ")

    phone = clean_phone(ask("Mobile number (10 digit): "))
    while phone is None:
        bad("Please enter a valid 10-digit mobile number.")
        phone = clean_phone(ask("Mobile number (10 digit): "))

    print()
    print("      " + paint("[1]", "yellow", "bold") + " Dine-in      " +
          paint("[2]", "yellow", "bold") + " Takeaway")
    info("You can type 1 / 2, or D / T, or the full name.")
    order_type = parse_order_type(ask("Order type             : "))
    while order_type is None:
        bad("Please type 1 (Dine-in) or 2 (Takeaway)  -  or D / T.")
        order_type = parse_order_type(ask("Order type             : "))

    existing = save_customer(name, phone)
    if existing:
        print()
        good(f"Welcome back, {name}!  Loyalty points: {existing['loyalty_points']}")
    return {"name": name, "phone": phone, "order_type": order_type}


def save_customer(name, phone):
    """Save / update customer. Returns old record if the phone already existed."""
    customers = load_csv(CUSTOMERS_FILE)
    existing = next((c for c in customers if c["phone"] == phone), None)
    old_copy = dict(existing) if existing else None
    if existing:
        existing["name"] = name
    else:
        customers.append({"phone": phone, "name": name, "loyalty_points": "0"})
    save_csv(CUSTOMERS_FILE, CUSTOMER_FIELDS, customers)
    return old_copy


# ----------------------------------------------------------------------------
#  CART / ORDER
# ----------------------------------------------------------------------------
def cart_subtotal(cart):
    return sum(item["price"] * item["quantity"] for item in cart.values())


def show_cart(cart):
    rows = []
    for item_id, item in cart.items():
        rows.append([(item_id, "yellow"), item["name"], str(item["quantity"]),
                     f"{item['price']:.2f}", f"{item['price'] * item['quantity']:.2f}"])
    print(paint("\n  YOUR CART", "bold", "magenta"))
    table(["ID", "ITEM", "QTY", "PRICE", "AMOUNT"], [3, 22, 4, 8, 10], rows, "cllrr")
    subtotal = cart_subtotal(cart)
    print(f"  Subtotal so far: {paint(f'Rs. {subtotal:.2f}', 'bold', 'white')}")
    if subtotal > DISCOUNT_LIMIT:
        good(f"{int(DISCOUNT_RATE * 100)}% discount unlocked!")
    else:
        gap = DISCOUNT_LIMIT - subtotal
        need = "any one more item" if gap <= 0 else f"more than Rs. {gap:.2f}"
        info(f"Add {need} to unlock {int(DISCOUNT_RATE * 100)}% OFF.")


def take_order(cart):
    while True:
        menu = load_menu()
        display_menu()
        item_id = ask("Enter item ID (0 = done): ")
        if item_id == "0":
            break
        selected = next((item for item in menu if item["item_id"] == item_id), None)
        if selected is None:
            bad("Invalid item ID. Try again.")
            continue
        if selected["available"].lower() != "yes" or stock_of(selected) <= 0:
            bad("Sorry, this item is currently unavailable.")
            continue
        try:
            quantity = int(ask("Quantity: "))
            if quantity <= 0:
                raise ValueError
        except ValueError:
            bad("Quantity must be a positive whole number.")
            continue

        already = cart.get(item_id, {}).get("quantity", 0)
        remaining = stock_of(selected) - already
        if quantity > remaining:
            warn(f"Sorry! Only {remaining} more of {selected['name']} can be added.")
            continue

        if item_id in cart:
            cart[item_id]["quantity"] += quantity
        else:
            cart[item_id] = {"name": selected["name"], "price": float(selected["price"]),
                             "quantity": quantity}
        good(f"{quantity} x {selected['name']} added.")
        show_cart(cart)
    return cart


def calculate_bill(cart):
    subtotal = cart_subtotal(cart)
    if subtotal > DISCOUNT_LIMIT:
        discount = subtotal * DISCOUNT_RATE
        label = f"Discount ({int(DISCOUNT_RATE * 100)}% OFF)"
    else:
        discount = 0.0
        label = "Discount"
    return subtotal, discount, subtotal - discount, label


def generate_bill(cart, customer, order_id):
    subtotal, discount, total, label = calculate_bill(cart)
    print()
    print(paint("╔" + "═" * (WIDTH - 2) + "╗", "green"))
    print(paint("║", "green") + paint("BYTE & BILL".center(WIDTH - 2), "bold", "yellow") + paint("║", "green"))
    print(paint("║", "green") + paint("CANTEEN ORDER RECEIPT".center(WIDTH - 2), "white") + paint("║", "green"))
    print(box_sep("green"))
    print(box_line("Order ID   : " + order_id, color="green"))
    print(box_line("Customer   : " + customer["name"], color="green"))
    print(box_line("Mobile     : " + mask_phone(customer["phone"]), color="green"))
    print(box_line("Order Type : " + customer["order_type"], color="green"))
    print(box_line("Date & Time: " + datetime.now().strftime("%d-%m-%Y %I:%M %p"), color="green"))
    print(box_sep("green"))
    print(box_line(f"{'ITEM':<24}{'QTY':>4}{'PRICE':>12}{'AMOUNT':>14}", style=("bold", "cyan"), color="green"))
    for item in cart.values():
        amount = item["price"] * item["quantity"]
        print(box_line(f"{item['name']:<24}{item['quantity']:>4}{item['price']:>12.2f}{amount:>14.2f}", color="green"))
    print(box_sep("green"))
    print(box_line("Subtotal", f"Rs. {subtotal:.2f}", color="green"))
    if discount > 0:
        print(box_line(label, f"- Rs. {discount:.2f}", style=("bold", "green"), color="green"))
    else:
        print(box_line(label, "Rs. 0.00", style=("dim",), color="green"))
    print(box_sep("green"))
    print(box_line("FINAL AMOUNT", f"Rs. {total:.2f}", style=("bold", "yellow"), color="green"))
    print(paint("╚" + "═" * (WIDTH - 2) + "╝", "green"))
    if discount > 0:
        good(f"You saved Rs. {discount:.2f} on this order!")
    return subtotal, discount, total


def next_order_id():
    prefix = "BB" + datetime.now().strftime("%Y%m%d")
    today = [r for r in load_csv(ORDERS_FILE) if r["order_id"].startswith(prefix)]
    return f"{prefix}-{len(today) + 1:03d}"


def update_stock(cart):
    menu = load_menu()
    for item_id, ordered in cart.items():
        for item in menu:
            if item["item_id"] == item_id:
                item["stock"] = str(max(0, stock_of(item) - ordered["quantity"]))
                if int(item["stock"]) == 0:
                    item["available"] = "no"
    save_menu(menu)


def award_loyalty_points(phone, total):
    customers = load_csv(CUSTOMERS_FILE)
    earned = int(total // 100) * POINTS_PER_100
    balance = 0
    for customer in customers:
        if customer["phone"] == phone:
            balance = int(customer.get("loyalty_points") or 0) + earned
            customer["loyalty_points"] = str(balance)
            break
    save_csv(CUSTOMERS_FILE, CUSTOMER_FIELDS, customers)
    return earned, balance


def save_order(order_id, cart, customer, subtotal, discount, total, payment_mode):
    date_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    item_text = "; ".join(f"{item['name']} x {item['quantity']}" for item in cart.values())
    with open(ORDERS_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=ORDER_FIELDS)
        writer.writerow({
            "order_id": order_id, "date_time": date_time,
            "customer_name": customer["name"], "phone": customer["phone"],
            "order_type": customer["order_type"], "items": item_text,
            "subtotal": f"{subtotal:.2f}", "discount": f"{discount:.2f}",
            "total": f"{total:.2f}", "payment_mode": payment_mode, "status": "Placed",
        })
    update_stock(cart)
    earned, balance = award_loyalty_points(customer["phone"], total)
    print()
    good(f"Order placed successfully!   Order ID: {paint(order_id, 'bold', 'yellow')}")
    info("Keep your Order ID and use 'Track my order' from the main menu.")
    if earned:
        good(f"You earned {earned} loyalty points!  Total points: {balance}")
    else:
        info(f"Total loyalty points: {balance}  (earn {POINTS_PER_100} points on every Rs. 100)")


def collect_feedback(order_id, customer_name):
    print()
    answer = ask("Would you like to give feedback? (yes/no): ").lower()
    if answer not in ("y", "yes"):
        return
    rating = None
    while rating is None:
        text = ask("Rate your experience (1-5, Enter to skip): ")
        if not text:
            return
        if text.isdigit() and 1 <= int(text) <= 5:
            rating = int(text)
        else:
            bad("Please enter a number from 1 to 5.")
    feedback = ask("Your feedback (optional): ")
    with open(FEEDBACK_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FEEDBACK_FIELDS)
        writer.writerow({"order_id": order_id, "customer_name": customer_name,
                         "rating": rating, "feedback": feedback})
    good("Thank you! Your feedback has been saved.")


def place_order():
    customer = get_customer_details()
    cart = take_order({})
    if not cart:
        warn("Order is empty.")
        return

    while True:
        show_cart(cart)
        print()
        print("      " + paint("[1]", "yellow", "bold") + " Proceed to billing    " +
              paint("[2]", "yellow", "bold") + " Add more items")
        print("      " + paint("[3]", "yellow", "bold") + " Remove an item        " +
              paint("[4]", "yellow", "bold") + " Cancel order")
        choice = ask("Choose: ")
        if choice == "1":
            break
        if choice == "2":
            take_order(cart)
        elif choice == "3":
            remove_id = ask("Enter item ID to remove: ")
            if remove_id in cart:
                del cart[remove_id]
                good("Item removed from order.")
            else:
                bad("Item not found in cart.")
            if not cart:
                warn("Order is empty.")
                return
        elif choice == "4":
            warn("Order cancelled.")
            return
        else:
            bad("Invalid choice.")

    order_id = next_order_id()
    bill = generate_bill(cart, customer, order_id)

    print()
    print("      " + paint("[1]", "yellow", "bold") + " Cash      " + paint("[2]", "yellow", "bold") + " UPI")
    payment_mode = None
    while payment_mode is None:
        text = ask("Payment mode: ").lower()
        payment_mode = {"1": "CASH", "cash": "CASH", "2": "UPI", "upi": "UPI"}.get(text)
        if payment_mode is None:
            bad("Please choose 1 (Cash) or 2 (UPI).")
    save_order(order_id, cart, customer, *bill, payment_mode)
    collect_feedback(order_id, customer["name"])


# ----------------------------------------------------------------------------
#  CUSTOMER: TRACK ORDER
# ----------------------------------------------------------------------------
def progress_bar(status):
    current = STATUS_FLOW.index(status) if status in STATUS_FLOW else 0
    parts = []
    for i, step in enumerate(STATUS_FLOW):
        if i <= current:
            parts.append(paint("██ " + step, "green", "bold"))
        else:
            parts.append(paint("░░ " + step, "grey"))
    return paint(" ─ ", "grey").join(parts)


def track_order():
    section("TRACK MY ORDER")
    order_id = ask("Enter your Order ID: ").upper()
    phone = clean_phone(ask("Enter your mobile number: ") or "")
    row = next((r for r in load_csv(ORDERS_FILE)
                if r["order_id"].upper() == order_id and phone and r["phone"] == phone), None)
    if row is None:
        bad("No order found for this Order ID and mobile number.")
        return
    print()
    print(f"  Order   : {paint(row['order_id'], 'bold', 'yellow')}  ({row['order_type']})")
    print(f"  Items   : {row['items']}")
    print(f"  Total   : Rs. {float(row['total']):.2f}")
    print()
    print("  " + progress_bar(row["status"]))


# ----------------------------------------------------------------------------
#  ADMIN: MENU / STOCK
# ----------------------------------------------------------------------------
def manage_menu():
    while True:
        section("MENU & STOCK MANAGEMENT", "magenta")
        print("      " + paint("[1]", "yellow", "bold") + " Add item     " +
              paint("[2]", "yellow", "bold") + " Update item")
        print("      " + paint("[3]", "yellow", "bold") + " Remove item  " +
              paint("[4]", "yellow", "bold") + " Back")
        choice = ask("Choose: ")
        menu = load_menu()

        if choice == "1":
            name = ask("Food item name: ")
            if not name:
                bad("Name cannot be empty.")
                continue
            try:
                price = float(ask("Price: Rs. "))
                stock = int(ask("Initial stock quantity: "))
                if price <= 0 or stock < 0:
                    raise ValueError
            except ValueError:
                bad("Enter a valid positive price and non-negative stock.")
                continue
            new_id = str(max([int(x["item_id"]) for x in menu], default=0) + 1)
            menu.append({"item_id": new_id, "name": name, "price": str(price),
                         "available": "yes", "stock": str(stock)})
            save_menu(menu)
            good("Item added successfully.")

        elif choice == "2":
            display_menu()
            item_id = ask("Enter item ID to update: ")
            item = next((i for i in menu if i["item_id"] == item_id), None)
            if item is None:
                bad("Item ID not found.")
                continue
            name = ask(f"New name [{item['name']}]: ")
            price_text = ask(f"New price [{item['price']}]: ")
            stock_text = ask(f"New stock [{item['stock']}]: ")
            status = ask("Available? (yes/no, Enter to keep): ").lower()
            try:
                new_price = float(price_text) if price_text else None
                new_stock = int(stock_text) if stock_text else None
                if (new_price is not None and new_price <= 0) or (new_stock is not None and new_stock < 0):
                    raise ValueError
            except ValueError:
                bad("Invalid price/stock. Nothing was changed.")
                continue
            if name:
                item["name"] = name
            if new_price is not None:
                item["price"] = str(new_price)
            if new_stock is not None:
                item["stock"] = str(new_stock)
                if new_stock > 0 and not status:
                    item["available"] = "yes"
            if status in ("yes", "no"):
                item["available"] = status
            save_menu(menu)
            good("Menu updated.")

        elif choice == "3":
            item_id = ask("Enter item ID to remove: ")
            item = next((i for i in menu if i["item_id"] == item_id), None)
            if item is None:
                bad("Item ID not found.")
            elif ask(f"Remove '{item['name']}'? (yes/no): ").lower() in ("y", "yes"):
                save_menu([i for i in menu if i["item_id"] != item_id])
                good("Item removed.")
        elif choice == "4":
            break
        else:
            bad("Invalid choice.")


# ----------------------------------------------------------------------------
#  ADMIN: ORDERS & REPORTS
# ----------------------------------------------------------------------------
STATUS_COLORS = {"Placed": "yellow", "Preparing": "magenta", "Ready": "cyan", "Completed": "green"}


def view_order_history():
    section("ORDER HISTORY", "magenta")
    rows = load_csv(ORDERS_FILE)
    if not rows:
        info("No previous orders found.")
        return
    data = []
    for r in rows:
        data.append([r["order_id"], r["customer_name"], r["date_time"][:16], r["order_type"],
                     f"{float(r['total']):.2f}", r["payment_mode"],
                     (r["status"], STATUS_COLORS.get(r["status"], "white"))])
    table(["ORDER ID", "CUSTOMER", "DATE & TIME", "TYPE", "TOTAL", "PAY", "STATUS"],
          [15, 12, 16, 8, 8, 4, 9], data, "lllcrcc")


def update_order_status():
    section("UPDATE ORDER STATUS", "magenta")
    rows = load_csv(ORDERS_FILE)
    if not rows:
        info("No orders found.")
        return
    order_id = ask("Enter Order ID: ").upper()
    row = next((r for r in rows if r["order_id"].upper() == order_id), None)
    if not row:
        bad("Order ID not found.")
        return
    print(f"  {row['customer_name']} | {row['items']} | Current: "
          + paint(row["status"], STATUS_COLORS.get(row["status"], "white"), "bold"))
    print("      [1] Preparing   [2] Ready   [3] Completed")
    choice = ask("Update status: ")
    statuses = {"1": "Preparing", "2": "Ready", "3": "Completed"}
    if choice not in statuses:
        bad("Invalid status.")
        return
    row["status"] = statuses[choice]
    save_csv(ORDERS_FILE, ORDER_FIELDS, rows)
    good("Order status updated.")


def sales_report():
    section("SALES REPORT", "magenta")
    start_date = ask("Start date (YYYY-MM-DD): ")
    end_date = ask("End date   (YYYY-MM-DD): ")
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
    except ValueError:
        bad("Invalid date format.")
        return
    if end < start:
        bad("End date cannot be earlier than start date.")
        return

    selected = []
    for row in load_csv(ORDERS_FILE):
        try:
            order_date = datetime.strptime(row["date_time"], "%Y-%m-%d %H:%M:%S").date()
        except ValueError:
            continue
        if start <= order_date <= end:
            selected.append(row)

    gross = sum(float(r["subtotal"]) for r in selected)
    discounts = sum(float(r["discount"]) for r in selected)
    net = sum(float(r["total"]) for r in selected)
    average = net / len(selected) if selected else 0
    print()
    print(paint(f"  Period: {start}  to  {end}", "bold", "white"))
    table(["SUMMARY", "VALUE"], [24, 16], [
        ["Number of orders", (str(len(selected)), "bold")],
        ["Gross sales", f"Rs. {gross:.2f}"],
        ["Discount given", f"Rs. {discounts:.2f}"],
        ["Net sales", (f"Rs. {net:.2f}", "bold", "green")],
        ["Average order value", f"Rs. {average:.2f}"],
    ], "lr")


def show_best_seller():
    section("BEST-SELLING ITEMS", "magenta")
    counts = {}
    for row in load_csv(ORDERS_FILE):
        for entry in row["items"].split(";"):
            if " x " in entry:
                name, quantity = entry.rsplit(" x ", 1)
                counts[name.strip()] = counts.get(name.strip(), 0) + int(quantity)
    if not counts:
        info("No sales data available yet.")
        return
    top = max(counts.values())
    for rank, (name, quantity) in enumerate(sorted(counts.items(), key=lambda x: x[1], reverse=True), 1):
        bar = "█" * max(1, round(quantity / top * 24))
        print(f"  {rank}. {name:<18}{paint(bar, 'yellow')} {quantity} sold")


def view_feedback():
    section("CUSTOMER FEEDBACK", "magenta")
    rows = load_csv(FEEDBACK_FILE)
    if not rows:
        info("No feedback received yet.")
        return
    data = []
    for r in rows:
        rating = int(r["rating"])
        color = "green" if rating >= 4 else "yellow" if rating == 3 else "red"
        data.append([r["customer_name"], (("█" * rating).ljust(5, "░") + f" {rating}/5", color), r["feedback"]])
    table(["CUSTOMER", "RATING", "FEEDBACK"], [14, 9, 30], data)
    average = sum(int(r["rating"]) for r in rows) / len(rows)
    print(f"  Average rating: {paint(f'{average:.1f} / 5', 'bold', 'yellow')}  ({len(rows)} reviews)")


def view_customers():
    section("CUSTOMERS & LOYALTY POINTS", "magenta")
    rows = load_csv(CUSTOMERS_FILE)
    if not rows:
        info("No customers yet.")
        return
    table(["MOBILE", "NAME", "POINTS"], [12, 22, 8],
          [[r["phone"], r["name"], r["loyalty_points"]] for r in rows], "llr")


# ----------------------------------------------------------------------------
#  ADMIN PANEL (password protected)
# ----------------------------------------------------------------------------
def admin_login():
    section("ADMIN LOGIN", "red")
    for attempt in range(3):
        try:
            password = input("  > Enter admin password: ").strip()
        except (EOFError, KeyboardInterrupt):
            return False
        if password == ADMIN_PASSWORD:
            good("Login successful.")
            return True
        bad(f"Wrong password. {2 - attempt} attempt(s) left.")
    return False


def admin_panel():
    if not admin_login():
        bad("Access denied.")
        return
    while True:
        section("ADMIN PANEL", "magenta")
        options = ["Manage menu / stock", "Update order status", "View order history",
                   "Sales report", "Best-selling items", "Customer feedback",
                   "Customers & loyalty points", "Logout"]
        for i, text in enumerate(options, 1):
            print("      " + paint(f"[{i}]", "yellow", "bold") + " " + text)
        choice = ask("Enter your choice: ")
        actions = {"1": manage_menu, "2": update_order_status, "3": view_order_history,
                   "4": sales_report, "5": show_best_seller, "6": view_feedback,
                   "7": view_customers}
        if choice in actions:
            actions[choice]()
        elif choice == "8":
            info("Logged out of admin panel.")
            break
        else:
            bad("Invalid choice. Please select 1-8.")


# ----------------------------------------------------------------------------
#  MAIN (customer-facing menu only)
# ----------------------------------------------------------------------------
def main():
    initialize_files()
    print_welcome()
    while True:
        section("MAIN MENU", "yellow")
        print("      " + paint("[1]", "yellow", "bold") + " View food menu")
        print("      " + paint("[2]", "yellow", "bold") + " Place new order")
        print("      " + paint("[3]", "yellow", "bold") + " Track my order")
        print("      " + paint("[4]", "yellow", "bold") + " Admin login")
        print("      " + paint("[5]", "yellow", "bold") + " Exit")
        choice = ask("Enter your choice: ")

        if choice == "1":
            display_menu()
        elif choice == "2":
            place_order()
        elif choice == "3":
            track_order()
        elif choice == "4":
            admin_panel()
        elif choice == "5":
            print()
            print(paint("  Thank you for choosing BYTE & BILL!", "bold", "green"))
            print(paint("  Fresh Food. Smart Billing. See you again!", "yellow"))
            break
        else:
            bad("Invalid choice. Please select 1-5.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print(paint("\n\n  Goodbye! Thanks for visiting BYTE & BILL.", "bold", "green"))
