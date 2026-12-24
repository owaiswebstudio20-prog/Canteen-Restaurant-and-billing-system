"Module 3: Daily Sales, Total Revenue, Order History, Sales Report"
import time
from getpass import getpass
from datetime import date
from io import BytesIO

import mysql.connector
from openpyxl import Workbook
from openpyxl.styles import Font

DB = {"host": "localhost", "user": "root", "database": "canteen_db"}


def create_reports_table():
    """Creating Table For Excel file."""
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


def run_query(sql, params=()):
    conn = mysql.connector.connect(**DB)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()


#Daily Sales:
def daily_sales():
    rows = run_query("""
        SELECT COUNT(*), IFNULL(SUM(total), 0)
        FROM orders WHERE DATE(order_date) = CURDATE()""")
    return ["Orders Today", "Sales Today"], rows


#Total Revenue:
def total_revenue():
    rows = run_query("""
        SELECT COUNT(*), IFNULL(SUM(total), 0) FROM orders""")
    return ["Total Orders", "Total Revenue"], rows


# Order History:
def order_history():
    rows = run_query("""
        SELECT order_id, order_date, customer_name, payment_method,
               subtotal, discount, total
        FROM orders ORDER BY order_date DESC""")
    return ["Order ID", "Date", "Customer", "Payment",
            "Subtotal", "Discount", "Total"], rows


#Sales Report:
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
    """For Saving Excel file in Report table."""
    file_name = f"{report_type}_{date.today()}.xlsx"
    conn = mysql.connector.connect(**DB)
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


if __name__ == "__main__":
    DB["password"] = getpass("Enter MySQL password: ")
    create_reports_table()
    print("Module 3 is running. for closing press Ctrl+C.")
    while True:
        try:
            generate_all()
        except Exception as error:
            print("error:", error)
        time.sleep(60)  
