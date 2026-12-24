# Module 1: Order and Billing (Flask + MySQL)

import mysql.connector
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # allow React to use this backend


# Function that creates a database connection
def connect_db():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",  # XAMPP has an empty password by default
        database="canteen_db"
    )
    return conn


# ---------- 1. MENU ----------
@app.get("/menu")
def show_menu():
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT item_id, name, price, category, available FROM menu_items")
    menu = cursor.fetchall()
    conn.close()

    for item in menu:
        item["price"] = float(item["price"])

    return jsonify(menu)


# ---------- 2. NEW ORDER ----------
@app.post("/orders")
def create_order():
    data = request.get_json(silent=True)

    # First check that the data is valid
    if type(data) != dict:
        return jsonify(error="Please send JSON data"), 400

    items = data.get("items")
    discount_percent = data.get("discount_percent", 0)
    customer_name = data.get("customer_name")

    if type(items) != list or len(items) == 0:
        return jsonify(error="Order is empty"), 400

    if type(discount_percent) != int and type(discount_percent) != float:
        return jsonify(error="Discount must be a number"), 400

    if discount_percent < 0 or discount_percent > 100:
        return jsonify(error="Discount must be between 0 and 100"), 400

    if not customer_name:
        customer_name = "Walk-in"

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    subtotal = 0
    order_lines = []  # details of each item are stored here

    for item in items:
        if type(item) != dict:
            conn.close()
            return jsonify(error="Invalid item"), 400

        item_id = item.get("item_id")
        quantity = item.get("quantity")

        if type(item_id) != int or type(quantity) != int or quantity <= 0:
            conn.close()
            return jsonify(error="Invalid item or quantity"), 400

        cursor.execute("SELECT * FROM menu_items WHERE item_id = %s", (item_id,))
        menu_item = cursor.fetchone()

        if menu_item == None:
            conn.close()
            return jsonify(error="Item not found"), 400

        if menu_item["available"] == 0:
            conn.close()
            return jsonify(error=menu_item["name"] + " is not available"), 400

        price = float(menu_item["price"])
        line_total = round(price * quantity, 2)
        subtotal = subtotal + line_total
        order_lines.append([item_id, quantity, price, line_total])

    # Calculate the bill
    subtotal = round(subtotal, 2)
    discount = round(subtotal * discount_percent / 100, 2)
    total = round(subtotal - discount, 2)

    # Save the order
    cursor.execute(
        "INSERT INTO orders (customer_name, subtotal, discount, total) VALUES (%s, %s, %s, %s)",
        (customer_name, subtotal, discount, total)
    )
    order_id = cursor.lastrowid  # number of the new order

    # Save the items of the order
    for line in order_lines:
        item_id = line[0]
        quantity = line[1]
        price = line[2]
        line_total = line[3]
        cursor.execute(
            "INSERT INTO order_items (order_id, item_id, quantity, unit_price, line_total) VALUES (%s, %s, %s, %s, %s)",
            (order_id, item_id, quantity, price, line_total)
        )

    conn.commit()  # save everything permanently
    conn.close()

    return jsonify(order_id=order_id, subtotal=subtotal, discount=discount, total=total), 201


# ---------- 3. RECEIPT ----------
@app.get("/orders/<int:order_id>/receipt")
def show_receipt(order_id):
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
    order = cursor.fetchone()

    if order == None:
        conn.close()
        return jsonify(error="Order not found"), 404

    cursor.execute(
        "SELECT menu_items.name, order_items.quantity, order_items.unit_price, order_items.line_total "
        "FROM order_items "
        "JOIN menu_items ON menu_items.item_id = order_items.item_id "
        "WHERE order_items.order_id = %s",
        (order_id,)
    )
    items = cursor.fetchall()
    conn.close()

    # Convert database numbers and date to a simple form
    order["subtotal"] = float(order["subtotal"])
    order["discount"] = float(order["discount"])
    order["total"] = float(order["total"])
    order["order_date"] = str(order["order_date"])[:16]

    for item in items:
        item["unit_price"] = float(item["unit_price"])
        item["line_total"] = float(item["line_total"])

    order["items"] = items
    return jsonify(order)


if __name__ == "__main__":
    app.run(debug=True)

        
