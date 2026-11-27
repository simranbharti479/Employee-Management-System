import csv
import io
import os
import secrets
import sqlite3
from datetime import date
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, g, jsonify, make_response
)
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "employee_hub.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this-secret-key")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT DEFAULT '',
            department TEXT NOT NULL,
            designation TEXT NOT NULL,
            salary REAL NOT NULL DEFAULT 0,
            joining_date TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS game_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            score INTEGER NOT NULL,
            played_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    admin = db.execute("SELECT id FROM admins WHERE username = ?", ("admin",)).fetchone()
    if not admin:
        db.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            ("admin", generate_password_hash("admin123"))
        )
    db.commit()
    db.close()


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(24)
    return session["csrf_token"]


@app.context_processor
def inject_globals():
    return {"csrf_token": csrf_token, "current_user": session.get("username")}


@app.before_request
def protect_post_requests():
    if request.method == "POST":
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        expected = session.get("csrf_token", "")
        if not sent or not expected or not secrets.compare_digest(sent, expected):
            if request.is_json:
                return jsonify({"error": "Invalid security token. Refresh and try again."}), 400
            flash("Your session token expired. Please try again.", "error")
            return redirect(request.referrer or url_for("dashboard"))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = get_db().execute(
            "SELECT * FROM admins WHERE username = ?", (username,)
        ).fetchone()
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["username"] = admin["username"]
            csrf_token()
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.", "error")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
    departments = db.execute(
        "SELECT department, COUNT(*) AS total FROM employees GROUP BY department ORDER BY total DESC"
    ).fetchall()
    salary_total = db.execute("SELECT COALESCE(SUM(salary), 0) FROM employees").fetchone()[0]
    recent = db.execute(
        "SELECT * FROM employees ORDER BY id DESC LIMIT 5"
    ).fetchall()
    top_scores = db.execute(
        "SELECT username, MAX(score) AS best_score FROM game_scores GROUP BY username ORDER BY best_score DESC LIMIT 5"
    ).fetchall()
    return render_template(
        "dashboard.html", total=total, departments=departments,
        salary_total=salary_total, recent=recent, top_scores=top_scores
    )


@app.route("/employees")
@login_required
def employees():
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    sql = "SELECT * FROM employees WHERE 1=1"
    params = []
    if q:
        sql += " AND (employee_code LIKE ? OR name LIKE ? OR email LIKE ? OR designation LIKE ?)"
        params.extend([f"%{q}%"] * 4)
    if department:
        sql += " AND department = ?"
        params.append(department)
    sql += " ORDER BY id DESC"
    db = get_db()
    rows = db.execute(sql, params).fetchall()
    depts = db.execute("SELECT DISTINCT department FROM employees ORDER BY department").fetchall()
    return render_template("employees.html", employees=rows, q=q, department=department, departments=depts)


@app.route("/employees/add", methods=["POST"])
@login_required
def add_employee():
    fields = {
        "employee_code": request.form.get("employee_code", "").strip(),
        "name": request.form.get("name", "").strip(),
        "email": request.form.get("email", "").strip(),
        "phone": request.form.get("phone", "").strip(),
        "department": request.form.get("department", "").strip(),
        "designation": request.form.get("designation", "").strip(),
        "joining_date": request.form.get("joining_date", "").strip(),
    }
    try:
        salary = float(request.form.get("salary", "0"))
        if salary < 0:
            raise ValueError
    except ValueError:
        flash("Please enter a valid non-negative salary.", "error")
        return redirect(url_for("employees"))
    if not all(fields[k] for k in ("employee_code", "name", "email", "department", "designation")):
        flash("Please fill all required fields.", "error")
        return redirect(url_for("employees"))
    try:
        get_db().execute("""
            INSERT INTO employees
            (employee_code, name, email, phone, department, designation, salary, joining_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (*fields.values(), salary))
        get_db().commit()
        flash("Employee added successfully.", "success")
    except sqlite3.IntegrityError:
        flash("That employee ID already exists.", "error")
    return redirect(url_for("employees"))


@app.route("/employees/<int:employee_id>/edit", methods=["POST"])
@login_required
def edit_employee(employee_id):
    fields = [
        request.form.get("employee_code", "").strip(),
        request.form.get("name", "").strip(),
        request.form.get("email", "").strip(),
        request.form.get("phone", "").strip(),
        request.form.get("department", "").strip(),
        request.form.get("designation", "").strip(),
        request.form.get("joining_date", "").strip(),
    ]
    try:
        salary = float(request.form.get("salary", "0"))
        if salary < 0:
            raise ValueError
    except ValueError:
        flash("Please enter a valid non-negative salary.", "error")
        return redirect(url_for("employees"))
    if not all(fields[i] for i in (0, 1, 2, 4, 5)):
        flash("Please fill all required fields.", "error")
        return redirect(url_for("employees"))
    try:
        get_db().execute("""
            UPDATE employees SET employee_code=?, name=?, email=?, phone=?,
            department=?, designation=?, joining_date=?, salary=? WHERE id=?
        """, (*fields, salary, employee_id))
        get_db().commit()
        flash("Employee details updated.", "success")
    except sqlite3.IntegrityError:
        flash("That employee ID is already in use.", "error")
    return redirect(url_for("employees"))


@app.route("/employees/<int:employee_id>/delete", methods=["POST"])
@login_required
def delete_employee(employee_id):
    get_db().execute("DELETE FROM employees WHERE id=?", (employee_id,))
    get_db().commit()
    flash("Employee record deleted.", "success")
    return redirect(url_for("employees"))


@app.route("/employees/export")
@login_required
def export_employees():
    rows = get_db().execute(
        "SELECT employee_code, name, email, phone, department, designation, salary, joining_date FROM employees ORDER BY name"
    ).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Employee ID", "Name", "Email", "Phone", "Department", "Designation", "Salary", "Joining Date"])
    for row in rows:
        writer.writerow(list(row))
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = "attachment; filename=employees.csv"
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    return response


@app.route("/game")
@login_required
def game():
    scores = get_db().execute(
        "SELECT username, MAX(score) AS best_score FROM game_scores GROUP BY username ORDER BY best_score DESC LIMIT 10"
    ).fetchall()
    return render_template("game.html", scores=scores)


@app.route("/api/game-score", methods=["POST"])
@login_required
def save_game_score():
    data = request.get_json(silent=True) or {}
    try:
        score = int(data.get("score", 0))
        if score < 0 or score > 100000:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid score"}), 400
    get_db().execute(
        "INSERT INTO game_scores (username, score) VALUES (?, ?)",
        (session.get("username", "admin"), score)
    )
    get_db().commit()
    return jsonify({"message": "Score saved", "score": score})


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
