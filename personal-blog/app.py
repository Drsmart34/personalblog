import json
import os
import secrets
from datetime import date
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, flash, redirect, render_template, request,
                   session, url_for)

app = Flask(__name__)
app.config.update(
    # Without SECRET_KEY set, you are logged out whenever the server restarts.
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    ADMIN_USERNAME=os.environ.get("ADMIN_USERNAME", "admin"),
    ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD", "changeme"),
    ARTICLES_DIR=Path(__file__).parent / "articles",
    SESSION_COOKIE_SAMESITE="Lax",
)


# ---------- Storage: one JSON file per article ----------

def article_path(article_id):
    return app.config["ARTICLES_DIR"] / f"{article_id}.json"


def get_article(article_id):
    try:
        data = json.loads(article_path(article_id).read_text(encoding="utf-8"))
    except FileNotFoundError:
        abort(404)
    return {**data, "id": article_id}


def list_articles():
    ids = [int(p.stem) for p in app.config["ARTICLES_DIR"].glob("*.json")
           if p.stem.isdecimal()]
    return sorted((get_article(i) for i in ids),
                  key=lambda a: (a["date"], a["id"]), reverse=True)


def save_article(data, article_id=None):
    folder = app.config["ARTICLES_DIR"]
    folder.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if article_id is None:
        article_id = max((a["id"] for a in list_articles()), default=0) + 1
        while True:
            try:  # "x" mode never overwrites an existing article
                with article_path(article_id).open("x", encoding="utf-8") as f:
                    f.write(text)
                return article_id
            except FileExistsError:
                article_id += 1
    # Write to a temp file first so a crash can't leave a half-written article.
    temp = article_path(article_id).with_suffix(".tmp")
    temp.write_text(text, encoding="utf-8")
    temp.replace(article_path(article_id))
    return article_id


# ---------- Helpers ----------

@app.template_filter("pretty_date")
def pretty_date(value):
    d = date.fromisoformat(value)
    return f"{d:%B} {d.day}, {d.year}"


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    if request.method == "POST":
        sent = request.form.get("csrf", "")
        expected = session.get("csrf", "")
        if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
            abort(400, "Your form expired. Go back, reload the page and try again.")


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def read_form():
    data = {
        "title": request.form.get("title", "").strip(),
        "date": request.form.get("date", "").strip(),
        "content": request.form.get("content", "").replace("\r\n", "\n").strip(),
    }
    errors = []
    if not data["title"]:
        errors.append("Enter a title.")
    try:
        data["date"] = date.fromisoformat(data["date"]).isoformat()
    except ValueError:
        errors.append("Enter a valid publishing date (YYYY-MM-DD).")
    if not data["content"]:
        errors.append("Write some content.")
    return data, errors


# ---------- Guest section ----------

@app.route("/")
@app.route("/home")
def home():
    return render_template("home.html", articles=list_articles())


@app.route("/article/<int:article_id>")
def article(article_id):
    return render_template("article.html", article=get_article(article_id))


# ---------- Authentication ----------

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        user_ok = secrets.compare_digest(
            request.form.get("username", "").encode(),
            app.config["ADMIN_USERNAME"].encode())
        password_ok = secrets.compare_digest(
            request.form.get("password", "").encode(),
            app.config["ADMIN_PASSWORD"].encode())
        if user_ok and password_ok:
            session.clear()
            session["admin"] = True
            return redirect(url_for("admin"))
        error = "Wrong username or password."
    return render_template("login.html", error=error)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))


# ---------- Admin section ----------

@app.route("/admin")
@admin_required
def admin():
    return render_template("admin.html", articles=list_articles())


@app.route("/new", methods=["GET", "POST"])
@admin_required
def new():
    data, errors = {"title": "", "date": date.today().isoformat(), "content": ""}, []
    if request.method == "POST":
        data, errors = read_form()
        if not errors:
            save_article(data)
            flash("Article published.")
            return redirect(url_for("admin"))
    return render_template("form.html", article=data, errors=errors,
                           heading="New Article", button="Publish")


@app.route("/edit/<int:article_id>", methods=["GET", "POST"])
@admin_required
def edit(article_id):
    data, errors = get_article(article_id), []
    if request.method == "POST":
        data, errors = read_form()
        if not errors:
            save_article(data, article_id)
            flash("Article updated.")
            return redirect(url_for("admin"))
    return render_template("form.html", article=data, errors=errors,
                           heading="Update Article", button="Update")


@app.route("/delete/<int:article_id>", methods=["GET", "POST"])
@admin_required
def delete(article_id):
    item = get_article(article_id)
    if request.method == "POST":
        article_path(article_id).unlink()
        flash("Article deleted.")
        return redirect(url_for("admin"))
    return render_template("delete.html", article=item)


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
