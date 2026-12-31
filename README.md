# Shooting Tracker

A multi-user performance journal for rifle athletes and coaches, built with Streamlit and Supabase.

Athletes can record practice and match sessions, track physical and mental factors, upload photos, view their progress, and choose a coach. Coaches can view only the athletes who have linked themselves, monitor squad trends, and leave session feedback.

## Features

- Athlete accounts and coach accounts
- Session logging for 10m, 50m prone, and 50m 3-position disciplines
- Integer and decimal scoring with configurable series and shots per series
- Training time, sleep, readiness, mental state, emotions, distractions, and notes
- Logbook editing and deletion
- Score, training-time, and factor charts
- Session photos stored in Supabase Storage
- Coach invitations and athlete-to-coach linking
- Coach squad summaries and rule-based attention flags
- Session-specific coach feedback
- Optional browser login persistence
- Demo sessions for exploring the dashboard

## Tech stack

- **Python 3**
- **Streamlit** for the web application
- **Supabase** for authentication, PostgreSQL data, storage, and row-level security
- **Pandas** and **NumPy** for data processing
- **Plotly** for charts
- **Pillow** for photo resizing and formatting

## Project structure

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit pages and application routing |
| `auth.py` | Supabase authentication and remembered logins |
| `db.py` | Sessions, comments, profiles, and photo data access |
| `insights.py` | Coach squad summary and attention flags |
| `sample_data.py` | Deterministic demo-session generator |
| `theme.py` | Shared visual theme and chart styling |
| `test_supabase.py` | Row-level security checks for users and sessions |
| `test_photos.py` | Storage and photo row-level security checks |
| `.streamlit/config.toml` | Streamlit appearance settings |

## Prerequisites

- Python 3.10 or newer
- A Supabase project
- Supabase tables and storage policies compatible with the application

## Supabase setup

The application expects the following Supabase resources:

- A `profiles` table with at least:
  - `id` (`uuid`, matching `auth.users.id`)
  - `full_name`
  - `role` (`athlete` or `coach`)
  - `coach_id` (`uuid`, optionally linked to a coach profile)
- A `sessions` table containing the fields read and written by `db.py`
- A `comments` table with `session_id`, `coach_id`, and `comment`
- A `photos` table with `session_id`, `photo_date`, `caption`, `path`, and `athlete_id`
- A public or restricted Storage bucket named `photos`
- Row-level security (RLS) so that:
  - athletes can access their own profiles and sessions
  - coaches can access linked athletes' profiles, sessions, photos, and feedback
  - strangers cannot read or modify unrelated records
  - only athletes can write their session and photo records
  - only coaches can write comments

When a user signs up, the app sends `full_name` and `role` in Supabase Auth metadata. A database trigger or equivalent signup workflow should create the corresponding `profiles` row. The athlete invite flow also sends `coach_id` in auth metadata.

To configure sign-in for local testing, open **Supabase > Authentication > Sign In / Providers > Email** and disable **Confirm email** if you want test accounts to log in immediately.

## Local setup

1. Clone the repository:

   ```bash
   git clone https://github.com/triesha-afk/Shooting-Tracker.git
   cd Shooting-Tracker
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

   On Windows:

   ```bash
   venv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create `.streamlit/secrets.toml`:

   ```toml
   SUPABASE_URL = "https://your-project.supabase.co"
   SUPABASE_KEY = "your-supabase-anon-key"
   APP_URL = "http://localhost:8501"
   ```

   `APP_URL` is optional and is used to generate athlete coach-invitation links. In deployed environments, set it to the public app URL.

   `.streamlit/secrets.toml` is ignored by Git and must not be committed.

5. Start the app:

   ```bash
   streamlit run app.py
   ```

Open the local URL printed by Streamlit, usually `http://localhost:8501`.

## Using the app

### Athlete

1. Create an account with the **Athlete** role.
2. Use **Log a session** to enter scores and training factors.
3. Review entries and charts in **Logbook** and **Dashboard**.
4. Add or remove photos in **Photos**.
5. Open **My coach** to link a coach or remove the existing link.
6. Use **Add 20 sample sessions** in the sidebar to populate the account with deterministic demo data.

### Coach

1. Create an account with the **Coach** role.
2. Open **Invite athletes** to copy an invite link.
3. Review linked athletes in **Coach view**.
4. Open athlete dashboards and photos, then leave feedback on individual sessions.

## Coach attention rules

The coach summary can flag an athlete when:

- the most recent 3-session average is at least 1.0 percentage points below the previous 3-session average
- recent average sleep is below 6.0 hours
- recent average stress is above 7.0 on the 1–10 scale

These thresholds are defined in `insights.py` and can be changed in code.

## Security checks

The repository includes two scripts that create temporary test users and verify Supabase access controls.

Before running them, configure `.streamlit/secrets.toml`, ensure test email confirmation is disabled, and make sure the matching tables and RLS policies already exist.

Run session and profile checks:

```bash
python test_supabase.py
```

Run photo and storage checks after creating the `photos` bucket and photo policies:

```bash
python test_photos.py
```

The scripts print `PASS` or `FAIL` for each check. They intentionally leave test accounts in Supabase Authentication, so delete users whose names begin with `Test` or `Photo` from the Supabase dashboard after testing.

## Deployment

To deploy on Streamlit Community Cloud or another Streamlit host:

1. Push the repository to a Git repository provider.
2. Set the main file to `app.py`.
3. Add `SUPABASE_URL`, `SUPABASE_KEY`, and `APP_URL` as application secrets.
4. Confirm that Supabase authentication, RLS policies, tables, and the `photos` bucket are production-ready.

Use the deployed HTTPS URL for `APP_URL`.
