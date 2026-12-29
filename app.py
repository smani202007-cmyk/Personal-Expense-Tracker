from datetime import date
from pathlib import Path
import sqlite3

from flask import Flask, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB_PATH = Path(__file__).with_name("expenses.db")


def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                amount REAL NOT NULL CHECK(amount > 0),
                category TEXT NOT NULL,
                expense_date TEXT NOT NULL,
                notes TEXT DEFAULT ''
            )
        """)


@app.route("/", methods=["GET"])
def index():
    month = request.args.get("month", date.today().strftime("%Y-%m"))
    category = request.args.get("category", "").strip()

    query = "SELECT * FROM expenses WHERE strftime('%Y-%m', expense_date) = ?"
    params = [month]
    if category:
        query += " AND category = ?"
        params.append(category)
    query += " ORDER BY expense_date DESC, id DESC"

    with get_db() as db:
        expenses = db.execute(query, params).fetchall()
        total = db.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses "
            "WHERE strftime('%Y-%m', expense_date) = ?", (month,)
        ).fetchone()[0]
        count = db.execute(
            "SELECT COUNT(*) FROM expenses WHERE strftime('%Y-%m', expense_date) = ?",
            (month,)
        ).fetchone()[0]
        categories = db.execute(
            "SELECT DISTINCT category FROM expenses ORDER BY category"
        ).fetchall()
        category_totals = db.execute(
            """SELECT category, SUM(amount) AS total
               FROM expenses
               WHERE strftime('%Y-%m', expense_date) = ?
               GROUP BY category ORDER BY total DESC""", (month,)
        ).fetchall()

    return render_template(
        "index.html", expenses=expenses, total=total, count=count,
        month=month, category=category, categories=categories,
        category_totals=category_totals
    )


@app.route("/add", methods=["POST"])
def add_expense():
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    expense_date = request.form.get("expense_date", "")
    notes = request.form.get("notes", "").strip()

    try:
        amount = float(request.form.get("amount", "0"))
    except ValueError:
        amount = 0

    if not title or not category or not expense_date or amount <= 0:
        flash("Enter a title, valid amount, category and date.", "error")
        return redirect(url_for("index"))

    with get_db() as db:
        db.execute(
            """INSERT INTO expenses (title, amount, category, expense_date, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (title, amount, category, expense_date, notes)
        )
    flash("Expense added successfully.", "success")
    return redirect(url_for("index", month=expense_date[:7]))


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete_expense(expense_id):
    with get_db() as db:
        db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    flash("Expense deleted.", "success")
    return redirect(url_for("index"))


@app.route("/edit/<int:expense_id>", methods=["POST"])
def edit_expense(expense_id):
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    expense_date = request.form.get("expense_date", "")
    notes = request.form.get("notes", "").strip()
    try:
        amount = float(request.form.get("amount", "0"))
    except ValueError:
        amount = 0

    if not title or not category or not expense_date or amount <= 0:
        flash("Please provide valid expense details.", "error")
        return redirect(url_for("index"))

    with get_db() as db:
        db.execute(
            """UPDATE expenses
               SET title = ?, amount = ?, category = ?, expense_date = ?, notes = ?
               WHERE id = ?""",
            (title, amount, category, expense_date, notes, expense_id)
        )
    flash("Expense updated.", "success")
    return redirect(url_for("index", month=expense_date[:7]))


init_db()

if __name__ == "__main__":
    app.run(debug=True)
