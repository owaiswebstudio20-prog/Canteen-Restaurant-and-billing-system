# Module 1: Order and Billing + Module 3: Sales Reports (Flask + MySQL)

import threading
import time
from datetime import date
from getpass import getpass
from io import BytesIO

import mysql.connector
from flask import Flask, jsonify, request
from flask_cors import CORS
from openpyxl import Workbook
from openpyxl.styles import Font

app = Flask(__name__)
CORS(app)  # allow React to use this backend

# password is asked when the program starts
DB = {"host": "localhost", "user": "root", "database": "canteen_db"}


def connect_db():
    return mysql.connector.connect(**DB)


def run_query(sql, params=()):
    conn = connect_db()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall() if cur.with_rows else []
    finally:
        conn.close()


# ==================== MODULE 1: ORDER AND BILLING ====================

# ---------- MENU ----------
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


# ---------- NEW ORDER ----------
@app.post("/orders")
def create_order():
    data = request.get_json(silent=True)

    if type(data) != dict:
        return jsonify(error="Please send JSON data"), 400

    items = data.get("items")
    discount_percent = data.get("discount_percent", 0)
    customer_name = data.get("customer_name")

    if type(items) != list or len(items) == 0:
        return jsonify(error="Order is empty"), 400

    if type(discount_percent) != int and type(discount_percent) != float:
        return jsonify(error="Discount must be a number"), 400

    # "not (0 <= x <= 100)" also rejects NaN
    if not (0 <= discount_percent <= 100):
        return jsonify(error="Discount must be between 0 and 100"), 400

    if not isinstance(customer_name, str) or not customer_name.strip():
        customer_name = "Walk-in"
    customer_name = customer_name.strip()[:100]

    conn = connect_db()

    try:
        cursor = conn.cursor(dictionary=True)

        subtotal = 0
        order_lines = []

        for item in items:
            if type(item) != dict:
                return jsonify(error="Invalid item"), 400

            item_id = item.get("item_id")
            quantity = item.get("quantity")

            if type(item_id) != int or type(quantity) != int or quantity <= 0 or quantity > 100:
                return jsonify(error="Invalid item or quantity"), 400

            cursor.execute("SELECT * FROM menu_items WHERE item_id = %s", (item_id,))
            menu_item = cursor.fetchone()

            if menu_item is None:
                return jsonify(error="Item not found"), 400

            if menu_item["available"] == 0:
                return jsonify(error=menu_item["name"] + " is not available"), 400

            price = float(menu_item["price"])
            line_total = round(price * quantity, 2)
            subtotal = subtotal + line_total
            order_lines.append([item_id, quantity, price, line_total])

        subtotal = round(subtotal, 2)
        discount = round(subtotal * discount_percent / 100, 2)
        total = round(subtotal - discount, 2)

        cursor.execute(
            "INSERT INTO orders (customer_name, subtotal, discount, total) VALUES (%s, %s, %s, %s)",
            (customer_name, subtotal, discount, total)
        )
        order_id = cursor.lastrowid

        for item_id, quantity, price, line_total in order_lines:
            cursor.execute(
                "INSERT INTO order_items (order_id, item_id, quantity, unit_price, line_total) VALUES (%s, %s, %s, %s, %s)",
                (order_id, item_id, quantity, price, line_total)
            )

        conn.commit()
        return jsonify(order_id=order_id, subtotal=subtotal, discount=discount, total=total), 201

    except mysql.connector.Error:
        conn.rollback()
        return jsonify(error="Order could not be saved"), 500

    finally:
        conn.close()


# ---------- RECEIPT ----------
@app.get("/orders/<int:order_id>/receipt")
def show_receipt(order_id):
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
    order = cursor.fetchone()

    if order is None:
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

    order["subtotal"] = float(order["subtotal"])
    order["discount"] = float(order["discount"])
    order["total"] = float(order["total"])
    order["order_date"] = str(order["order_date"])[:16]

    for item in items:
        item["unit_price"] = float(item["unit_price"])
        item["line_total"] = float(item["line_total"])

    order["items"] = items
    return jsonify(order)


# ==================== MODULE 3: SALES REPORTS ====================

def create_reports_table():
    """Creating table for Excel files."""
    run_query("""
        CREATE TABLE IF NOT EXISTS reports (
            report_id   INT AUTO_INCREMENT PRIMARY KEY,
            report_type VARCHAR(50) NOT NULL,
            report_date DATE NOT NULL,
            file_name   VARCHAR(150) NOT NULL,
            file_data   LONGBLOB NOT NULL,
            updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            UNIQUE (report_type, report_date)
        )""")


def daily_sales():
    rows = run_query("""
        SELECT COUNT(*), IFNULL(SUM(total), 0)
        FROM orders WHERE DATE(order_date) = CURDATE()""")
    return ["Orders Today", "Sales Today"], rows


def total_revenue():
    rows = run_query("SELECT COUNT(*), IFNULL(SUM(total), 0) FROM orders")
    return ["Total Orders", "Total Revenue"], rows


def order_history():
    rows = run_query("""
        SELECT order_id, order_date, customer_name, payment_method,
               subtotal, discount, total
        FROM orders ORDER BY order_date DESC""")
    return ["Order ID", "Date", "Customer", "Payment",
            "Subtotal", "Discount", "Total"], rows


def sales_report():
    rows = run_query("""
        SELECT DATE(order_date) AS sale_date, COUNT(*), SUM(total)
        FROM orders GROUP BY DATE(order_date) ORDER BY sale_date""")
    return ["Date", "Orders", "Revenue"], rows


def make_excel(title, headers, rows):
    """Data to Excel file."""
    wb = Workbook()
    ws = wb.active
    ws.title = title
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in rows:
        ws.append(list(row))
    for column in ws.columns:
        ws.column_dimensions[column[0].column_letter].width = 22
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def save_to_database(report_type, data):
    """Saving Excel file in reports table."""
    file_name = f"{report_type}_{date.today()}.xlsx"
    conn = connect_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO reports (report_type, report_date, file_name, file_data)
            VALUES (%s, CURDATE(), %s, %s)
            ON DUPLICATE KEY UPDATE file_data = %s""",
                    (report_type, file_name, data, data))
        conn.commit()
    finally:
        conn.close()
    with open(file_name, "wb") as f:
        f.write(data)


def generate_all():
    reports = {
        "daily_sales": daily_sales,
        "total_revenue": total_revenue,
        "order_history": order_history,
        "sales_report": sales_report,
    }
    for name, function in reports.items():
        headers, rows = function()
        save_to_database(name, make_excel(name, headers, rows))
    print("4 reports have been saved.")


def report_loop():
    """Updates the reports every 60 seconds."""
    while True:
        try:
            generate_all()
        except Exception as error:
            print("error:", error)
        time.sleep(60)


@app.get("/reports")
def show_reports():
    reports = {"daily_sales": daily_sales, "total_revenue": total_revenue,
               "order_history": order_history, "sales_report": sales_report}
    result = {}
    for name, function in reports.items():
        headers, rows = function()
        result[name] = [{h: str(v) for h, v in zip(headers, row)} for row in rows]
    return jsonify(result)


if __name__ == "__main__":
    DB["password"] = "***osama123***" 
    create_reports_table()

    # runs in the background so that the server can work at the same time
    threading.Thread(target=report_loop, daemon=True).start()

    # use_reloader=False stops the program from starting twice
    app.run(debug=True, use_reloader=False)