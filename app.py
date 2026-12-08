
from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import date

app = Flask(__name__)

# Database connection
def get_db_connection():
    conn = sqlite3.connect("expenses.db")
    conn.row_factory = sqlite3.Row
    return conn

# Create database tables
def create_tables():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            type TEXT NOT NULL,
            date TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT UNIQUE NOT NULL,
            amount REAL NOT NULL
        )
    """)

    conn.commit()
    conn.close()

# Dashboard
@app.route("/")
def index():
    conn = get_db_connection()

    income = conn.execute(
        "SELECT SUM(amount) FROM transactions WHERE type='Income'"
    ).fetchone()[0] or 0

    expenses = conn.execute(
        "SELECT SUM(amount) FROM transactions WHERE type='Expense'"
    ).fetchone()[0] or 0

    transactions = conn.execute(
        "SELECT * FROM transactions ORDER BY date DESC, id DESC"
    ).fetchall()

    current_month = date.today().strftime("%Y-%m")

    budget = conn.execute(
        "SELECT amount FROM budgets WHERE month=?",
        (current_month,)
    ).fetchone()

    monthly_expenses = conn.execute(
        """SELECT SUM(amount) FROM transactions
        WHERE type='Expense' AND date LIKE ?""",
        (current_month + "%",)
    ).fetchone()[0] or 0

    conn.close()

    budget_amount = budget["amount"] if budget else 0

    return render_template(
        "index.html",
        income=income,
        expenses=expenses,
        balance=income-expenses,
        transactions=transactions,
        budget=budget_amount,
        monthly_expenses=monthly_expenses,
        remaining_budget=budget_amount-monthly_expenses
    )

# Add income or expense
@app.route("/add", methods=["POST"])
def add():
    title = request.form["title"]
    amount = float(request.form["amount"])
    category = request.form["category"]
    transaction_type = request.form["type"]
    transaction_date = request.form["date"]

    if amount <= 0 or transaction_type not in ["Income", "Expense"]:
        return "Invalid transaction details", 400

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO transactions
        (title, amount, category, type, date)
        VALUES (?, ?, ?, ?, ?)
    """, (title, amount, category, transaction_type, transaction_date))

    conn.commit()
    conn.close()

    return redirect(url_for("index"))

# Delete transaction
@app.route("/delete/<int:id>", methods=["POST"])
def delete(id):
    conn = get_db_connection()

    conn.execute(
        "DELETE FROM transactions WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("index"))

# Set monthly budget
@app.route("/budget", methods=["POST"])
def set_budget():
    month = request.form["month"]
    amount = float(request.form["amount"])

    if amount <= 0:
        return "Budget must be greater than zero", 400

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO budgets (month, amount)
        VALUES (?, ?)
        ON CONFLICT(month)
        DO UPDATE SET amount=excluded.amount
    """, (month, amount))

    conn.commit()
    conn.close()

    return redirect(url_for("index"))

if __name__ == "__main__":
    create_tables()
    app.run(debug=True)
