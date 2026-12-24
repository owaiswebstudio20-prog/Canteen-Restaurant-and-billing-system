"""Runs all three modules together:  py app.py"""
import threading
import time
from getpass import getpass
from io import BytesIO

from flask import jsonify, send_file

import module1
import module2
import module3

app = module1.app
app.register_blueprint(module2.menu_bp)

# Module 1 uses the same password (no need to edit that file)
module1.connect_db = module2.connect_db


# Lets the frontend download an Excel report
@app.get("/reports/<report_type>")
def download_report(report_type):
    rows = module3.run_query(
        "SELECT file_name, file_data FROM reports WHERE report_type = %s "
        "ORDER BY report_date DESC LIMIT 1", (report_type,))
    if not rows:
        return jsonify(error="Report not found"), 404
    name, data = rows[0]
    return send_file(BytesIO(bytes(data)), as_attachment=True,
                     download_name=name)


def keep_making_reports():
    while True:
        try:
            module3.generate_all()
        except Exception as error:
            print("Report error:", error)
        time.sleep(60)


if __name__ == "__main__":
    module3.DB["password"] = getpass("Enter MySQL password: ")
    module3.create_reports_table()
    threading.Thread(target=keep_making_reports, daemon=True).start()
    app.run(debug=False)
