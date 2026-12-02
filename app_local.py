import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "test"
DB_FILE = "local.db"
ADMIN_USER, ADMIN_PASSWORD = "admin", "admin123"

def q(sql, params=(), commit=False):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cur = conn.execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    if commit:
        conn.commit()
    conn.close()
    for r in rows:
        if isinstance(r.get("created_at"), str):
            r["created_at"] = datetime.fromisoformat(r["created_at"])
    return rows

def init_db():
    q("""CREATE TABLE IF NOT EXISTS departments(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, description TEXT)""", commit=True)
    q("""CREATE TABLE IF NOT EXISTS announcements(
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""", commit=True)
    if not q("SELECT * FROM departments"):
        q("""INSERT INTO departments(name, description) VALUES
          ('Computer Science','Programming, AI and networks'),
          ('Mathematics','Pure and applied mathematics'),
          ('Physics','Classical and modern physics')""", commit=True)
        q("""INSERT INTO announcements(title, content) VALUES
          ('Welcome','Welcome to the new academic year'),
          ('Exams','Exam schedule will be published soon')""", commit=True)

def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return f(*a, **k)
    return wrapper

@app.route("/")
def home():
    news = q("SELECT * FROM announcements ORDER BY created_at DESC, id DESC LIMIT 3")
    return render_template("home.html", news=news)

@app.route("/departments")
def departments():
    return render_template("departments.html", departments=q("SELECT * FROM departments ORDER BY name"))

@app.route("/news")
def news():
    return render_template("news.html", news=q("SELECT * FROM announcements ORDER BY created_at DESC, id DESC"))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form["username"] == ADMIN_USER and request.form["password"] == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin"))
        error = "Invalid username or password"
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/admin")
@login_required
def admin():
    return render_template("admin.html", news=q("SELECT * FROM announcements ORDER BY created_at DESC, id DESC"))

@app.route("/admin/add", methods=["POST"])
@login_required
def add():
    q("INSERT INTO announcements(title, content) VALUES(?,?)",
      (request.form["title"], request.form["content"]), commit=True)
    return redirect(url_for("admin"))

@app.route("/admin/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit(id):
    if request.method == "POST":
        q("UPDATE announcements SET title=?, content=? WHERE id=?",
          (request.form["title"], request.form["content"], id), commit=True)
        return redirect(url_for("admin"))
    return render_template("edit.html", item=q("SELECT * FROM announcements WHERE id=?", (id,))[0])

@app.route("/admin/delete/<int:id>", methods=["POST"])
@login_required
def delete(id):
    q("DELETE FROM announcements WHERE id=?", (id,), commit=True)
    return redirect(url_for("admin"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)