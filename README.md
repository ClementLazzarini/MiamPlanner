# 🥑 MiamPlanner

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2_LTS-092E20?style=for-the-badge&logo=django&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

> **A minimalist, personal meal planner that focuses on what matters.**
> *Just you, your recipes, and your weekly plan.*

---

## 📋 About

**MiamPlanner** solves a simple problem: planning meals without drowning in features.

* 🔒 **Private** — a single staff account, everything behind a login, not indexed by search engines.
* 🍳 **Recipes** — name, times, ingredients, steps, source link, tags and meal moments (breakfast, lunch, snack, dinner).
* 🎲 **Weekly generator** — pick the slots you want, optionally filter by tags (the current season is pre-selected), and get a random week with no duplicate recipe while enough candidates remain.
* 📅 **My menu** — the generated week is stored in the database, so it is the same on your phone and your computer.
* 🚫 **No micro-management** — no stock tracking by the gram.

## 🛠 Tech Stack

| Component | Technology |
| :--- | :--- |
| **Backend** | Django 5.2 LTS, SQLite |
| **Frontend** | Tailwind CSS v4 (django-tailwind), Alpine.js |
| **Hosting** | PythonAnywhere (free tier) |

## 🚀 Local setup

Requirements: Python 3.10+, Node.js & npm (only to rebuild the CSS).

```bash
git clone https://github.com/ClementLazzarini/MiamPlanner.git
cd MiamPlanner
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env           # then set DJANGO_SECRET_KEY (and NPM_BIN_PATH on Windows)
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

CSS (only when templates change):

```bash
python manage.py tailwind install   # once
python manage.py tailwind start     # watch mode during development
python manage.py tailwind build     # minified build, commit it before deploying
```

Tests:

```bash
python manage.py test recettes
```

## ⚙️ Configuration

All settings come from environment variables, loaded from `.env` (see `.env.example`):

| Variable | Purpose |
| :--- | :--- |
| `DJANGO_SECRET_KEY` | Required when `DJANGO_DEBUG=False`. |
| `DJANGO_DEBUG` | `True` locally, `False` in production (default). |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | e.g. `https://you.pythonanywhere.com`. |
| `DJANGO_SECURE_SSL_REDIRECT` | `False` when the host already forces HTTPS. |
| `NPM_BIN_PATH` | Path to npm for `manage.py tailwind`. |
| `DJANGO_SQLITE_PATH` | Optional: use another SQLite file (e.g. a scratch copy). |

## 📦 Deployment (PythonAnywhere)

1. Build the CSS locally (`python manage.py tailwind build`), commit and push.
2. In a PythonAnywhere Bash console: clone (or `git pull`), create a virtualenv, `pip install -r requirements.txt`.
3. Create `.env` next to `manage.py` with production values (`DJANGO_DEBUG=False`, a fresh secret key, hosts, CSRF origins).
4. `python manage.py migrate` and `python manage.py collectstatic --noinput`.
5. Web tab: set the virtualenv, point the WSGI file to `config.settings`, map `/static/` to the `staticfiles/` folder, enable **Force HTTPS**, then **Reload**.
6. Log in regularly and click **Run until…** on the Web tab: free web apps are paused when unused. Download `db.sqlite3` from time to time as a backup.

Step-by-step guide (in French), with the WSGI file to paste: [docs/deploiement-pythonanywhere.md](docs/deploiement-pythonanywhere.md).

## 📄 License

MIT License.
Made with ❤️ by **Clément Lazzarini**.
