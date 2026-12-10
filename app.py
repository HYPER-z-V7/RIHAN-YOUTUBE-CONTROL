import os, sqlite3, secrets, hmac
from functools import wraps
from datetime import datetime, timezone
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(APP_DIR, "rihan_panel.db"))
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "RIHAN")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "ChangeThisPassword123!")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            body TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS links (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            url TEXT NOT NULL, created_at TEXT NOT NULL
        );
        """)

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response

@app.route("/")
def index():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    with db() as con:
        stats = {
            "tasks": con.execute("SELECT COUNT(*) FROM tasks").fetchone()[0],
            "done": con.execute("SELECT COUNT(*) FROM tasks WHERE done=1").fetchone()[0],
            "notes": con.execute("SELECT COUNT(*) FROM notes").fetchone()[0],
            "links": con.execute("SELECT COUNT(*) FROM links").fetchone()[0],
        }
        tasks = con.execute("SELECT * FROM tasks ORDER BY id DESC LIMIT 5").fetchall()
    return render_template("dashboard.html", stats=stats, tasks=tasks, page="dashboard")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if hmac.compare_digest(username, ADMIN_USERNAME) and hmac.compare_digest(password, ADMIN_PASSWORD):
            session.clear()
            session["logged_in"] = True
            session["username"] = username
            session.permanent = True
            return redirect(url_for("index"))
        flash("Username অথবা password সঠিক নয়।", "error")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks_page():
    with db() as con:
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            if title and len(title) <= 180:
                con.execute("INSERT INTO tasks(title, created_at) VALUES(?,?)", (title, now()))
                flash("Task যোগ হয়েছে।", "success")
            else:
                flash("Task title 1–180 অক্ষরের মধ্যে দিন।", "error")
            return redirect(url_for("tasks_page"))
        tasks = con.execute("SELECT * FROM tasks ORDER BY done ASC, id DESC").fetchall()
    return render_template("tasks.html", tasks=tasks, page="tasks")

@app.post("/tasks/<int:item_id>/toggle")
@login_required
def toggle_task(item_id):
    with db() as con:
        con.execute("UPDATE tasks SET done=CASE done WHEN 1 THEN 0 ELSE 1 END WHERE id=?", (item_id,))
    return redirect(url_for("tasks_page"))

@app.post("/tasks/<int:item_id>/delete")
@login_required
def delete_task(item_id):
    with db() as con:
        con.execute("DELETE FROM tasks WHERE id=?", (item_id,))
    flash("Task মুছে ফেলা হয়েছে।", "success")
    return redirect(url_for("tasks_page"))

@app.route("/notes", methods=["GET", "POST"])
@login_required
def notes_page():
    with db() as con:
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            body = request.form.get("body", "").strip()
            if title and len(title) <= 120 and len(body) <= 10000:
                con.execute("INSERT INTO notes(title,body,created_at) VALUES(?,?,?)", (title, body, now()))
                flash("Note সংরক্ষণ হয়েছে।", "success")
            else:
                flash("Title দিন (সর্বোচ্চ ১২০ অক্ষর); note সর্বোচ্চ ১০,০০০ অক্ষর।", "error")
            return redirect(url_for("notes_page"))
        notes = con.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
    return render_template("notes.html", notes=notes, page="notes")

@app.post("/notes/<int:item_id>/delete")
@login_required
def delete_note(item_id):
    with db() as con:
        con.execute("DELETE FROM notes WHERE id=?", (item_id,))
    return redirect(url_for("notes_page"))

@app.route("/links", methods=["GET", "POST"])
@login_required
def links_page():
    with db() as con:
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            url = request.form.get("url", "").strip()
            if not url.startswith(("https://", "http://")):
                url = "https://" + url
            if title and len(title) <= 120 and len(url) <= 500 and url.startswith(("https://", "http://")):
                con.execute("INSERT INTO links(title,url,created_at) VALUES(?,?,?)", (title, url, now()))
                flash("Link সংরক্ষণ হয়েছে।", "success")
            else:
                flash("সঠিক title ও URL দিন।", "error")
            return redirect(url_for("links_page"))
        links = con.execute("SELECT * FROM links ORDER BY id DESC").fetchall()
    return render_template("links.html", links=links, page="links")

@app.post("/links/<int:item_id>/delete")
@login_required
def delete_link(item_id):
    with db() as con:
        con.execute("DELETE FROM links WHERE id=?", (item_id,))
    return redirect(url_for("links_page"))

@app.route("/tools")
@login_required
def tools_page():
    return render_template("tools.html", page="tools")

@app.route("/health")
def health():
    return jsonify({"status": "ok", "app": "RIHAN SUPER ALL-IN-ONE PANEL"})

@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="এই পেজটি পাওয়া যায়নি।"), 404

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
