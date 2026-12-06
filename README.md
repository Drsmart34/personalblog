https://roadmap.sh/projects/personal-blog
# personalblog
A personal blog built with Python and Flask. Visitors can browse and read articles, while the admin logs in to a protected dashboard to publish, edit and delete them. Pages are rendered on the server with Jinja, HTML and CSS, and each article is stored as a JSON file. A practice project covering templating, forms, authentication and file handling.
# Personal Blog

Flask + Jinja templates + one JSON file per article. No database, no JavaScript.

## Run

    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python app.py

Open http://127.0.0.1:5000. Log in at /login with `admin` / `changeme`.

## Settings (environment variables)

| Variable | Purpose | Default |
|---|---|---|
| ADMIN_USERNAME | Admin user | admin |
| ADMIN_PASSWORD | Admin password | changeme |
| SECRET_KEY | Signs the session cookie | random on each start |
| FLASK_DEBUG | Set to 1 for auto-reload (local only) | off |

## Pages

| URL | Access | Page |
|---|---|---|
| / or /home | anyone | article list |
| /article/<id> | anyone | one article |
| /login | anyone | admin login |
| /admin | admin | dashboard |
| /new | admin | add article |
| /edit/<id> | admin | edit article |
| /delete/<id> | admin | confirm and delete |

## Notes

- Articles live in `articles/<id>.json`. Two samples are included.
- Content is plain text; line breaks are kept and HTML is escaped.
- A future publishing date does not hide an article.
- Before putting it online: change the password, set SECRET_KEY, serve over HTTPS
  with a production server (not `python app.py`), and add login rate limiting.
