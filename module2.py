"""Module 2: Menu Management (add, update, delete, view food items)"""
import mysql.connector
from flask import Blueprint, jsonify, request

from module3 import DB  # database settings are kept in one place

menu_bp = Blueprint("menu", __name__)


def connect_db():
    return mysql.connector.connect(**DB)


def check_item(data):
    """Return an error message if the data is invalid, otherwise None."""
    if not isinstance(data, dict):
        return "Please send JSON data"
    name, category = data.get("name"), data.get("category")
    price, available = data.get("price"), data.get("available", 1)
    if not isinstance(name, str) or not 0 < len(name.strip()) <= 100:
        return "Name is required (max 100 letters)"
    if not isinstance(category, str) or not 0 < len(category.strip()) <= 50:
        return "Category is required (max 50 letters)"
    if type(price) not in (int, float) or not 0 <= price <= 99999999:
        return "Price must be a number, 0 or more"
    if available not in (0, 1):
        return "Available must be 0 or 1"
    return None


def change(sql, params):
    """Run an INSERT, UPDATE or DELETE query."""
    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.lastrowid, cursor.rowcount
    finally:
        conn.close()


def read(sql, params=()):
    conn = connect_db()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        conn.close()


def find_item(item_id):
    rows = read("SELECT item_id, name, price, category, available "
                "FROM menu_items WHERE item_id = %s", (item_id,))
    if not rows:
        return None
    rows[0]["price"] = float(rows[0]["price"])
    return rows[0]


# VIEW one item (the full menu comes from GET /menu in Module 1)
@menu_bp.get("/menu/<int:item_id>")
def view_item(item_id):
    item = find_item(item_id)
    if item is None:
        return jsonify(error="Item not found"), 404
    return jsonify(item)


# ADD
@menu_bp.post("/menu")
def add_item():
    data = request.get_json(silent=True)
    error = check_item(data)
    if error:
        return jsonify(error=error), 400
    try:
        new_id, _ = change(
            "INSERT INTO menu_items (name, price, category, available) "
            "VALUES (%s, %s, %s, %s)",
            (data["name"].strip(), data["price"],
             data["category"].strip(), data.get("available", 1)))
    except mysql.connector.IntegrityError:
        return jsonify(error="An item with this name already exists"), 409
    return jsonify(find_item(new_id)), 201


# UPDATE (name, price, category, available)
@menu_bp.put("/menu/<int:item_id>")
def update_item(item_id):
    old = find_item(item_id)
    if old is None:
        return jsonify(error="Item not found"), 404
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Please send JSON data"), 400
    new = {**old, **data}  # fields that are not sent keep their old values
    error = check_item(new)
    if error:
        return jsonify(error=error), 400
    try:
        change("UPDATE menu_items SET name=%s, price=%s, category=%s, "
               "available=%s WHERE item_id=%s",
               (new["name"].strip(), new["price"], new["category"].strip(),
                new["available"], item_id))
    except mysql.connector.IntegrityError:
        return jsonify(error="An item with this name already exists"), 409
    return jsonify(find_item(item_id))


# DELETE
@menu_bp.delete("/menu/<int:item_id>")
def delete_item(item_id):
    if find_item(item_id) is None:
        return jsonify(error="Item not found"), 404
    try:
        change("DELETE FROM menu_items WHERE item_id = %s", (item_id,))
    except mysql.connector.IntegrityError:
        # An item that already has orders cannot be deleted
        change("UPDATE menu_items SET available = 0 WHERE item_id = %s",
               (item_id,))
        return jsonify(message="Item has old orders, marked unavailable")
    return jsonify(message="Item deleted")


# CATEGORIES: view
@menu_bp.get("/categories")
def view_categories():
    rows = read("SELECT DISTINCT category FROM menu_items ORDER BY category")
    return jsonify([row["category"] for row in rows])


# CATEGORIES: rename
@menu_bp.put("/categories")
def rename_category():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Please send JSON data"), 400
    old, new = data.get("old_name"), data.get("new_name")
    if not isinstance(old, str) or not isinstance(new, str) \
            or not 0 < len(new.strip()) <= 50:
        return jsonify(error="old_name and new_name are required"), 400
    _, count = change("UPDATE menu_items SET category=%s WHERE category=%s",
                      (new.strip(), old))
    if count == 0:
        return jsonify(error="Category not found"), 404
    return jsonify(message="Category renamed", items_changed=count)
