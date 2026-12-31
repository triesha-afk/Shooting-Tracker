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

Use the deployed HTTPS URL for `APP_URL`.
