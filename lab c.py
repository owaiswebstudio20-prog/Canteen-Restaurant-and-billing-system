"""Menu Management System - restaurant menu CRUD with JSON storage."""
import json
import math
from pathlib import Path

DATA_FILE = Path(__file__).with_name("menu.json")


def load_menu():
    if not DATA_FILE.exists():
        return []
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        # Stop here so a damaged file is not overwritten with an empty menu
        raise SystemExit(f"Error: {DATA_FILE} is damaged. Fix or rename it first.")


def save_menu(menu):
    DATA_FILE.write_text(json.dumps(menu, indent=4), encoding="utf-8")


def ask_text(prompt, default=None):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        if default is not None:
            return default
        print("This field cannot be empty.")


def ask_price(prompt, default=None):
    while True:
        value = input(prompt).strip()
        if not value and default is not None:
            return default
        try:
            price = float(value)
            if math.isfinite(price) and price > 0:
                return price
        except ValueError:
            pass
        print("Enter a valid price greater than 0.")


def find_by_id(menu):
    value = input("Enter item ID: ").strip()
    for item in menu:
        if str(item["id"]) == value:
            return item
    print("Item not found.")
    return None


def show_items(items):
    if not items:
        print("No items found.")
        return
    print(f"\n{'ID':<5}{'Name':<25}{'Category':<15}{'Price':>10}")
    print("-" * 55)
    for i in sorted(items, key=lambda x: (x["category"].lower(), x["name"].lower())):
        print(f"{i['id']:<5}{i['name']:<25}{i['category']:<15}{i['price']:>10.2f}")


def add_item(menu):
    name = ask_text("Item name: ")
    if any(i["name"].lower() == name.lower() for i in menu):
        print("This item already exists.")
        return
    menu.append({
        "id": max((i["id"] for i in menu), default=0) + 1,
        "name": name,
        "category": ask_text("Category: "),
        "price": ask_price("Price: "),
    })
    save_menu(menu)
    print("Item added.")


def view_menu(menu):
    show_items(menu)


def search_items(menu):
    word = ask_text("Search name or category: ").lower()
    show_items([i for i in menu
                if word in i["name"].lower() or word in i["category"].lower()])


def update_item(menu):
    item = find_by_id(menu)
    if not item:
        return
    print("Press Enter to keep the current value.")
    name = ask_text(f"Name [{item['name']}]: ", item["name"])
    if any(i is not item and i["name"].lower() == name.lower() for i in menu):
        print("Another item already has this name.")
        return
    item["name"] = name
    item["category"] = ask_text(f"Category [{item['category']}]: ", item["category"])
    item["price"] = ask_price(f"Price [{item['price']}]: ", item["price"])
    save_menu(menu)
    print("Item updated.")


def delete_item(menu):
    item = find_by_id(menu)
    if item and input(f"Delete '{item['name']}'? (y/n): ").strip().lower() == "y":
        menu.remove(item)
        save_menu(menu)
        print("Item deleted.")


def main():
    menu = load_menu()
    actions = {
        "1": ("Add item", add_item),
        "2": ("View menu", view_menu),
        "3": ("Search", search_items),
        "4": ("Update item", update_item),
        "5": ("Delete item", delete_item),
    }
    while True:
        print("\n===== MENU MANAGEMENT SYSTEM =====")
        for key, (label, _) in actions.items():
            print(f"{key}. {label}")
        print("0. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "0":
            print("Goodbye!")
            break
        if choice in actions:
            actions[choice][1](menu)
        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()