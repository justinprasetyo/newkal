# NewKal

**A spaced-repetition calendar for people who teach themselves.**

You learn something, add it to NewKal, and it tells you exactly when to revisit it: tomorrow, then in 3 days, then a week, then longer and longer, as long as you keep remembering it. Reviews you nail get pushed further out. Reviews you botch come back sooner. Over time, each topic earns a mastery level based on how well (and how consistently) you've recalled it.

**Live app:** https://newkal.onrender.com
*(Hosted on free tiers, so the first load after a quiet period can take 30+ seconds while the servers wake up.)*

<!-- Add a screenshot or short GIF here, e.g. ![NewKal calendar](docs/screenshot.png) -->

---

## Features

- **Review calendar** – a month view that shows what you learned and what's scheduled on each day, with prev/next/today navigation.
- **Daily inbox** – a checklist of today's due reviews so you know exactly what to do right now.
- **Long-term topics** – things you want to still know in months. Each one is scheduled on an expanding review schedule.
- **Short-term daily logs** – quick notes about what you learned today, with an editable description.
- **Honest self-rating** – after each review you pick how it went: *forgot, eh, okay, well, perfect*.
- **Mastery levels** – every topic ranks up from *Beginner* to *Washed*, *Intermediate*, *Advanced*, and *Mastered*, with a stamp animation on rank-up.
- **Streak and on-time %** – a streak counter for consecutive active days, plus the percentage of reviews you completed on schedule.
- **Undo** – mis-clicked a rating? Undo your last review and the topic rolls back to its previous state.
- **Accounts** – sign up, log in, and keep your own private data. Passwords are hashed, and every query is scoped to the logged-in user.
- **Timezone-aware** – "today" is calculated in your browser's timezone, not the server's.

## How the scheduling works

Each topic has an *interval step* that maps to a number of days until the next review:

| Step | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|------|---|---|---|---|---|---|---|---|---|
| Days | 0 | 1 | 3 | 7 | 16 | 35 | 70 | 180 | 365 |

When you complete a review, your rating moves the step:

| Rating | Effect |
|--------|--------|
| forgot (0) | Back to step 1 |
| eh (25) | Back one step (minimum step 1) |
| okay (50) | Stay on the same step (from steps 0 and 1 it still moves forward one) |
| well (75) / perfect (100) | Advance one step |

If you review late, the next interval counts from the day you actually reviewed, not from when it was due.

**Mastery** combines how well you recall a topic with how far along the schedule it is:

```
mastery = (average rating across all reviews × current interval step) / 5
```

So five perfect reviews in a row reach 100. Levels unlock above 20 (*Washed*), 50 (*Intermediate*), 75 (*Advanced*), and 90 (*Mastered*). Good ratings alone aren't enough. You have to keep showing up as the intervals grow.

## Tech stack

| Layer | Tools |
|-------|-------|
| Backend | Python, Flask, Flask-Limiter (rate limiting) |
| Database | PostgreSQL via `psycopg2` with a thread-safe connection pool |
| Frontend | Vanilla JavaScript, HTML, CSS (no framework) |
| Auth | Server-side sessions, `werkzeug` password hashing (scrypt) |
| Tests | `pytest` against a separate test database |
| Hosting | Render (web service) and Neon (Postgres), served with `gunicorn` |

## Project structure

```
app.py          Flask app and API routes
database.py    Connection pool, schema (init_db), topic queries
retention.py   Review logic: scheduling, mastery, undo, streak, on-time %
dailylog.py     Daily log queries
inbox.py        Today's-reviews query
security.py     Register/login/logout, login_required, per-user "today"
errors.py       Custom exceptions that map to HTTP status codes
templates/      index.html (single-page UI)
static/         JS modules (api, auth, calendar, topics, inbox, ...), CSS, images
tests/          pytest suite
```

## Running locally

**Prerequisites:** Python 3.10+ and a PostgreSQL database.

```bash
git clone https://github.com/justinprasetyo/newkal.git
cd newkal
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```
DATABASE_URL=postgresql://user:password@localhost:5432/newkal
SECRET_KEY=some-long-random-string
```

Create the tables, then start the app:

```bash
python database.py     # runs init_db(): creates the users, topics, and daily_log tables
python app.py          # serves on http://localhost:8080 (override with PORT)
```

## Running the tests

Tests run against their own database and **refuse to run unless the database name contains `test`**, so they can never touch real data.

```bash
pip install -r requirements-dev.txt
createdb newkal_test
export TEST_DATABASE_URL=postgresql://localhost/newkal_test
python database.py     # with DATABASE_URL pointed at the test DB, to create the tables
pytest
```

## Deployment

NewKal runs on Render with a Neon Postgres database. Set these environment variables on the web service:

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | Postgres connection string (Neon's pooled connection string works well) |
| `SECRET_KEY` | Signs session cookies. Changing it logs everyone out |

Start command:

```bash
gunicorn app:app -k gthread --workers 2 --threads 4 --bind 0.0.0.0:$PORT
```

Because serverless Postgres can suspend and drop idle connections, `get_db()` tests each pooled connection with a quick `SELECT 1` and replaces dead ones before running a query.

## Security notes

- Passwords are hashed and salted; they are never stored in plain text.
- Session cookies are `HttpOnly`, `Secure`, and `SameSite=Lax`.
- Login and registration are rate-limited (5 attempts per 5 minutes).
- Every database query filters by the logged-in `user_id`, so users can only see and modify their own data.
- All SQL uses parameterized queries.

## Roadmap

- [ ] Server-side length limits for topic names and daily-log text
- [ ] Disable submit buttons while requests are in flight
- [ ] Combine the streak, on-time %, and inbox queries into one database round trip
- [ ] Editable topic and log names
- [ ] Calendar day shading that gets darker with more activity
- [ ] Skills leaderboard
- [ ] Day, week, and year calendar views
- [ ] More tests: review scheduling, daily-log CRUD, auth flows

## Known quirks

- The calendar uses the `en-CA` locale to get ISO-style (`YYYY-MM-DD`) dates. Worth revisiting for international users.

## Feedback

NewKal is early and actively changing. If something breaks, confuses you, or annoys you, open an issue or tell me directly. That's the most useful thing you can do!
