# app – Hall of Tourneys (Flask)

## How the code is organized

Every request goes through the same layers. Each layer only talks to the one below it:

```text
routes/        HTTP in, template out. No game rules here.
   │
services/      the game rules: who may do what, dice, gold, tournaments
   │
repositories/  database queries, one file per area
   │
models/        SQLAlchemy tables
```

```text
app/
├── app.py            create_app(): config, extensions, blueprints, error pages
├── config.py         settings from env vars (or /etc/hall/app.env on a server)
├── extensions.py     db (SQLAlchemy), login_manager, storage
├── storage.py        pictures in S3 (any S3 API); off when S3_ENDPOINT is empty
├── cli.py            flask commands: init-db, seed
├── errors.py         NotFound, NotAllowed, ValidationError + error pages
├── models/  repositories/  services/  routes/
├── templates/        Jinja, one folder per area (+ partials/ for shared macros)
├── static/           style.css, js/ (live updates, search, signup stats)
├── data/             seed: add_data.py + portraits, sigils, item pictures
├── tests/services/   unit tests, one file per service
└── requirements.txt
```

## Where each feature lives

Some areas have a game name and a code name. This table maps them:

| Feature | Model | Repository | Service | Routes | Templates |
|---|---|---|---|---|---|
| Sign up, log in | `user` | `user_repo` | `auth_service` | `auth_routes` | `auth/` |
| Book of knights, lords, profiles | `user`, `knights`, `houses` | `knight_repo`, `house_repo` | `book_service`, `profile_service` | `book_routes`, `profile_routes` | `book/` |
| Joining a house | `house_requests`, `house_approval` | `house_request_repo` | `house_request_service`, `house_membership_service` | `house_request_routes` | `house_requests/` |
| Duels | `battles` | `battle_repo` | `battle_service`, `dice` | `battle_routes` | `battles/` |
| Tournaments | `tournaments` | `tournament_repo` | `tournament_service` | `tournament_routes` | `tournaments/` |
| Gold | `knights.gold_balance` | `knight_repo` | `balance_service` | – | – |
| Shop and armory | `items`, `equipment` | `inventory_repo` | `inventory_service` | `inventory_routes` | `armory/` |
| Companies | `companies`, `company_requests` | `company_repo` | `company_service` | `company_routes` | `companies/` |
| Gossip (spy) | `spy` | `gossip_repo` | `spy_service` | `book_routes` | `book/` |
| Exile, IP blocking | `exiles`, `user_ips` | `exile_repo` | `exile_service` | `exile_routes` | `exile/` |
| Notifications, inbox | `notifications` | `notification_repo` | `notification_service` | `notification_routes` | `book/inbox.html` |
| Live updates | – | – | `live_service` | `live_routes` | `static/js/live.js` |
| Pictures | `picture` | `picture_repo` | – | `picture_routes` | – |

## Settings

| Env var | Required | What |
|---|---|---|
| `DATABASE_URL` | yes | `postgresql+psycopg2://user:password@host:5432/hall` |
| `SECRET_KEY` | yes | Flask session key |
| `S3_ENDPOINT`, `S3_BUCKET` | no | picture storage; empty `S3_ENDPOINT` = pictures off |
| `S3_ACCESS_KEY`, `S3_SECRET_KEY` | no | only for non-AWS S3 (SeaweedFS locally); on AWS the server's IAM role is used |
| `BATTLE_GOLD_REWARD` | no | gold a duel costs and pays out, default `10` |
| `EXILE_SWITCH` | no | `1` turns exile IP blocking on |
| `HALL_ENV_FILE` | no | env file to load, default `/etc/hall/app.env` |

Locally, put them in `app/.env` (gitignored).

## Run locally

Needs Python 3.11+ and a PostgreSQL database.

```bash
cd app
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app app init-db     # create the tables (and the bucket if S3 is on)
flask --app app seed        # houses, knights, nobles, items
flask --app app run --debug
```

Open http://127.0.0.1:5000. Seed users: the password is the last word of the name, lowercase (Jon Snow → `snow`).

## Tests

```bash
cd app
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest tests -v
```

## Rules for new code

- A new rule goes in a **service**, a new query in a **repository**; routes stay thin.
- Raise `ValidationError`, `NotAllowed` or `NotFound` (from `errors.py`); the error pages handle them.
- New service → new test file in `tests/services/`.
- **Database changes:** there is no Flask-Migrate yet. `init-db` creates new tables but never changes
  existing ones, so a new column needs SQL (`ALTER TABLE ... ADD COLUMN ...`) on every database.
  Put it in the PR's "How to test".
