import tkinter as tk
from tkinter import messagebox, simpledialog
import hashlib
import json
import os
from datetime import datetime, timedelta
from collections import Counter
from tkinter import font as tkFont

INVENTORY_FILE = "inventory.json"
SALES_FILE = "sales.json"

inventory = {}
sales_data = []

# 🔐 Hashed passwords
EMPLOYEE_PASSWORD_HASH = hashlib.sha256("admin123".encode()).hexdigest()
MANAGER_PASSWORD_HASH = hashlib.sha256("manager123".encode()).hexdigest()


def load_inventory():
    global inventory
    if os.path.exists(INVENTORY_FILE):
        with open(INVENTORY_FILE, "r") as f:
            inventory = json.load(f)


def save_inventory():
    with open(INVENTORY_FILE, "w") as f:
        json.dump(inventory, f)


def load_sales():
    global sales_data
    if os.path.exists(SALES_FILE):
        with open(SALES_FILE, "r") as f:
            raw = json.load(f)
            for sale in raw:
                sale["timestamp"] = datetime.fromisoformat(sale["timestamp"])
            sales_data = raw


def save_sales():
    with open(SALES_FILE, "w") as f:
        serializable = [
            {**sale, "timestamp": sale["timestamp"].isoformat()}
            for sale in sales_data
        ]
        json.dump(serializable, f)


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def add_update_product():
    name = simpledialog.askstring("Product Name", "Enter product name:")
    if not name:
        return
    try:
        quantity = int(simpledialog.askstring("Quantity", "Enter quantity:"))
        price = float(simpledialog.askstring("Price", "Enter price:"))
    except (TypeError, ValueError):
        messagebox.showerror("Error", "Invalid quantity or price.")
        return

    if name in inventory:
        inventory[name]['quantity'] += quantity
        inventory[name]['price'] = price
    else:
        inventory[name] = {'quantity': quantity, 'price': price}

    save_inventory()
    messagebox.showinfo("Success", f"{name} updated successfully!")


def view_inventory():
    inv = "\n".join(
        f"{item}: {data['quantity']} units @ E{data['price']}"
        for item, data in inventory.items()
    )
    messagebox.showinfo("Inventory", inv or "Inventory is empty.")


def get_sales_report(period="daily"):
    now = datetime.now()
    if period == "daily":
        start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "weekly":
        start_time = now - timedelta(days=7)

    filtered = [sale for sale in sales_data if sale["timestamp"] >= start_time]

    total_revenue = sum(sale["price"] * sale["quantity"] for sale in filtered)
    product_counter = Counter(sale["product"] for sale in filtered)
    most_sold = product_counter.most_common(1)[0] if product_counter else ("None", 0)

    return {
        "total_revenue": total_revenue,
        "total_items_sold": sum(sale["quantity"] for sale in filtered),
        "most_sold_product": most_sold
    }


def show_report(period):
    report = get_sales_report(period)
    message = (
        f"{period.capitalize()} Sales Report:\n"
        f"Total Revenue: E{report['total_revenue']:.2f}\n"
        f"Total Items Sold: {report['total_items_sold']}\n"
        f"Most Sold Product: {report['most_sold_product'][0]} "
        f"({report['most_sold_product'][1]} units)"
    )
    messagebox.showinfo(f"{period.capitalize()} Report", message)


def employee_login():
    password = simpledialog.askstring("Login", "Enter employee password:", show='*')
    if hash_password(password) == EMPLOYEE_PASSWORD_HASH:
        employee_menu()
    else:
        messagebox.showerror("Access Denied", "Wrong password!")


def manager_login():
    password = simpledialog.askstring("Manager Login", "Enter manager password:", show='*')
    if hash_password(password) == MANAGER_PASSWORD_HASH:
        manager_menu()
    else:
        messagebox.showerror("Access Denied", "Wrong password!")


def employee_menu():
    menu = tk.Toplevel()
    menu.title("Employee Menu")

    tk.Button(menu, text="Add/Update Product", command=add_update_product).pack(pady=5)
    tk.Button(menu, text="View Inventory", command=view_inventory).pack(pady=5)
    tk.Button(menu, text="Close", command=menu.destroy).pack(pady=5)


def manager_menu():
    menu = tk.Toplevel()
    menu.title("Manager Menu")

    tk.Label(menu, text="Sales Reports", font=("Arial", 14)).pack(pady=10)
    tk.Button(menu, text="Daily Sales Report", command=lambda: show_report("daily")).pack(pady=5)
    tk.Button(menu, text="Weekly Sales Report", command=lambda: show_report("weekly")).pack(pady=5)
    tk.Button(menu, text="Close", command=menu.destroy).pack(pady=10)


def customer_menu():
    cart = {}

    def order_product():
        name = simpledialog.askstring("Order Product", "Enter product name:")
        if name not in inventory or inventory[name]['quantity'] <= 0:
            messagebox.showerror("Unavailable", "Product not available.")
            return

        try:
            max_qty = inventory[name]['quantity']
            qty = int(simpledialog.askstring("Quantity", f"Enter quantity (max {max_qty}):"))
        except (TypeError, ValueError):
            return

        if qty <= max_qty:
            cart[name] = cart.get(name, 0) + qty
            inventory[name]['quantity'] -= qty
            save_inventory()
            messagebox.showinfo("Added", f"{qty} {name}(s) added to cart.")
        else:
            messagebox.showerror("Error", "Not enough stock.")

    def view_cart():
        total = 0
        items = []
        for item, qty in cart.items():
            price = inventory[item]['price']
            subtotal = qty * price
            total += subtotal
            items.append(f"{item}: {qty} x E{price} = E{subtotal}")
        items.append(f"\nTotal: E{total}")
        messagebox.showinfo("Your Cart", "\n".join(items) if cart else "Cart is empty.")

    def checkout():
        if cart:
            total = sum(qty * inventory[item]['price'] for item, qty in cart.items())
            for item, qty in cart.items():
                price = inventory[item]['price']
                sales_data.append({
                    "product": item,
                    "quantity": qty,
                    "price": price,
                    "timestamp": datetime.now()
                })
            save_sales()
            messagebox.showinfo("Checkout", f"Total: E{total}\nThank you for your order!")
        else:
            messagebox.showinfo("Checkout", "Cart is empty.")
        menu.destroy()

    menu = tk.Toplevel()
    menu.title("Customer Menu")

    tk.Button(menu, text="Order Product", command=order_product).pack(pady=5)
    tk.Button(menu, text="View Cart", command=view_cart).pack(pady=5)
    tk.Button(menu, text="Checkout", command=checkout).pack(pady=5)
    tk.Button(menu, text="Exit", command=menu.destroy).pack(pady=5)


def main_menu():
    load_inventory()
    load_sales()

    root = tk.Tk()
    root.title("🖨️ Print Design Inventory System")


    default_font = tkFont.Font(family="Arial", size=16)
    title_font = tkFont.Font(family="Arial", size=20, weight="bold")

    root.option_add("*Font", default_font)


    tk.Label(root, text="Welcome to Print Design!", font=("Arial", 16)).pack(pady=10)
    tk.Button(root, text="Employee Login", command=employee_login).pack(pady=5)
    tk.Button(root, text="Manager Login", command=manager_login).pack(pady=5)
    tk.Button(root, text="Customer", command=customer_menu).pack(pady=5)
    tk.Button(root, text="Exit", command=root.quit).pack(pady=10)

    root.mainloop()


main_menu()