import os, time
import psycopg2, psycopg2.extras
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret")
DATABASE_URL = os.environ["DATABASE_URL"]
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

def db():
    return psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor)

def init_db():
    for _ in range(15):                     
        try:
            conn = db(); break
        except psycopg2.OperationalError:
            time.sleep(2)
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS departments(
        id SERIAL PRIMARY KEY, name TEXT NOT NULL, description TEXT);""")
    cur.execute("""CREATE TABLE IF NOT EXISTS announcements(
        id SERIAL PRIMARY KEY, title TEXT NOT NULL, content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT NOW());""")
    cur.execute("SELECT COUNT(*) AS c FROM departments")
    if cur.fetchone()["c"] == 0:
        cur.execute("""INSERT INTO departments(name, description) VALUES
          ('Computer Science','Programming, AI and networks'),
          ('Mathematics','Pure and applied mathematics'),
          ('Physics','Classical and modern physics');""")
        cur.execute("""INSERT INTO announcements(title, content) VALUES
          ('Welcome','Welcome to the new academic year'),
          ('Exams','Exam schedule will be published soon');""")
    conn.commit(); conn.close()

def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return f(*a, **k)
    return wrapper

@app.route("/")
def home():
    conn = db(); cur = conn.cursor()
    cur.execute("SELECT * FROM announcements ORDER BY created_at DESC LIMIT 3")
    news = cur.fetchall(); conn.close()
    return render_template("home.html", news=news)

@app.route("/departments")
def departments():
    conn = db(); cur = conn.cursor()
    cur.execute("SELECT * FROM departments ORDER BY name")
    rows = cur.fetchall(); conn.close()
    return render_template("departments.html", departments=rows)

@app.route("/news")
def news():
    conn = db(); cur = conn.cursor()
    cur.execute("SELECT * FROM announcements ORDER BY created_at DESC")
    rows = cur.fetchall(); conn.close()
    return render_template("news.html", news=rows)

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
    session.clear(); return redirect(url_for("home"))

@app.route("/admin")
@login_required
def admin():
    conn = db(); cur = conn.cursor()
    cur.execute("SELECT * FROM announcements ORDER BY created_at DESC")
    rows = cur.fetchall(); conn.close()
    return render_template("admin.html", news=rows)

@app.route("/admin/add", methods=["POST"])
@login_required
def add():
    conn = db(); cur = conn.cursor()
    cur.execute("INSERT INTO announcements(title, content) VALUES(%s,%s)",
                (request.form["title"], request.form["content"]))
    conn.commit(); conn.close()
    return redirect(url_for("admin"))

@app.route("/admin/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit(id):
    conn = db(); cur = conn.cursor()
    if request.method == "POST":
        cur.execute("UPDATE announcements SET title=%s, content=%s WHERE id=%s",
                    (request.form["title"], request.form["content"], id))
        conn.commit(); conn.close()
        return redirect(url_for("admin"))
    cur.execute("SELECT * FROM announcements WHERE id=%s", (id,))
    item = cur.fetchone(); conn.close()
    return render_template("edit.html", item=item)

@app.route("/admin/delete/<int:id>", methods=["POST"])
@login_required
def delete(id):
    conn = db(); cur = conn.cursor()
    cur.execute("DELETE FROM announcements WHERE id=%s", (id,))
    conn.commit(); conn.close()
    return redirect(url_for("admin"))

init_db()