"""app.py - the DINING ROOM. What athletes and coaches see, once they are logged in."""
from datetime import date

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

import auth
import db
import insights
import sample_data
from theme import ACCENT, MUTED, SURFACE, apply_theme, style_chart

st.set_page_config(page_title="Shooting Tracker", layout="wide")
apply_theme()

TIME_COLS = ["min_live_fire", "min_dry_fire", "min_physical", "min_mental", "min_admin"]
DISCIPLINES = ["10m Air Rifle", "50m Rifle Prone", "50m Rifle 3-Position", "Other"]
MEALS = ["Ate well", "Light meal", "Skipped"]
BRAND = '<div class="brand">Shooting Tracker</div><div class="tagline">Performance journal</div>'


def flash(message):
    """Show a message at the top of the next page draw (survives a rerun)."""
    st.session_state["flash"] = message


# ---------------------------------------------------------------- login screen
def auth_screen():
    _, middle, _ = st.columns([1, 1.5, 1])
    with middle:
        st.markdown(BRAND, unsafe_allow_html=True)
        invite = st.query_params.get("invite")   # set when someone opens a coach's invite link
        if invite:
            st.info("You have been invited by a coach. Open the Create account tab to join. "
                    "You will be linked to them automatically.")
        login_tab, signup_tab = st.tabs(["Log in", "Create account"])

        with login_tab, st.form("login_form"):
            email = st.text_input("Email", key="li_email")
            password = st.text_input("Password", type="password", key="li_password")
            remember = st.checkbox("Keep me logged in on this device", value=True, key="li_remember")
            go = st.form_submit_button("Log in", type="primary")
        if go:
            try:
                auth.sign_in(email.strip(), password, remember)
                st.rerun()
            except Exception as err:
                st.error(f"Could not log in: {err}")

        with signup_tab, st.form("signup_form"):
            name = st.text_input("Full name", key="su_name")
            email = st.text_input("Email", key="su_email")
            password = st.text_input("Password (at least 6 characters)", type="password", key="su_password")
            role = st.radio("I am a", ["Athlete", "Coach"], horizontal=True, key="su_role")
            go = st.form_submit_button("Create account", type="primary")
        if go:
            if not name.strip() or not email.strip() or len(password) < 6:
                st.error("Please enter your name, an email, and a password of at least 6 characters.")
            else:
                try:
                    auth.sign_up(email.strip(), password, name.strip(), role.lower(), coach_id=invite)
                    st.rerun()
                except Exception as err:
                    st.error(f"Could not create the account: {err}. "
                             "If you already have an account with this email, use the Log in tab.")


auth.start()   # remember-me: log back in from the saved ticket if there is one
if auth.profile() is None:
    auth_screen()
    st.stop()

# ---------------------------------------------------------------- logged in: sidebar
me_profile = auth.profile()
me = me_profile["id"]
my_name = me_profile["full_name"]
is_coach = me_profile["role"] == "coach"

st.sidebar.markdown(BRAND, unsafe_allow_html=True)
st.sidebar.caption(f"Signed in as {my_name} ({me_profile['role']})")
pages = ["Coach view"] if is_coach else ["Log a session", "Logbook", "Dashboard", "Photos", "My coach"]
page = st.sidebar.radio("Go to", pages, key=f"nav_{me_profile['role']}")

if not is_coach:
    st.sidebar.divider()
    st.sidebar.caption("Demo data")
    if st.sidebar.button("Add 20 sample sessions"):
        db.add_sessions(sample_data.make_sessions(my_name))
        st.sidebar.success("Sample sessions added.")

st.sidebar.divider()
if st.sidebar.button("Log out"):
    auth.sign_out()
    st.rerun()

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))


# ---------------------------------------------------------------- the shared form
def _val(d, key, default):
    """Read a saved value, falling back to a default when it is missing."""
    v = d.get(key)
    return default if v is None or pd.isna(v) else v


def _options(options, current):
    """Make sure a saved value is in a dropdown list."""
    return options if current in options else options + [current]


def save_photos(files, session_id, photo_date, caption=""):
    for f in files or []:
        db.add_photo(session_id, photo_date, caption, f.getvalue())


def session_form(prefix, d=None, submit_label="Save session", clear=False):
    """Draw the session form. Returns (entry, photos) when submitted, else (None, None).

    d      = an existing session (to edit it), or None for a blank form
    prefix = a unique name so two forms never mix up their boxes
    """
    d = d or {}

    def key(name):
        return f"{prefix}_{name}"

    old_scores = [float(x) for x in str(_val(d, "series_scores", "")).split(",") if x]

    # These three sit OUTSIDE the form because changing them must redraw the form.
    c1, c2, c3 = st.columns(3)
    types = ["Integer", "Decimal"]
    score_type = c1.radio("Score type", types, horizontal=True, key=key("type"),
                          index=types.index(_val(d, "score_type", "Integer")))
    n_series = c2.slider("Number of series", 1, 6, len(old_scores) or 6, key=key("n"))
    shots = c3.number_input("Shots per series", 1, 60, int(_val(d, "shots_per_series", 10)),
                            key=key("shots"))

    per_shot_max = 10.9 if score_type == "Decimal" else 10.0
    series_max = round(shots * per_shot_max, 1)

    with st.form(key("form"), clear_on_submit=clear):
        st.subheader("1. Session basics")
        a, b, c, e_ = st.columns(4)
        session_date = a.date_input("Date", pd.to_datetime(_val(d, "session_date", date.today())).date(),
                                    key=key("date"))
        current = _val(d, "discipline", DISCIPLINES[0])
        disc_list = _options(DISCIPLINES, current)
        discipline = b.selectbox("Discipline", disc_list, index=disc_list.index(current),
                                 key=key("disc"))
        stypes = ["Training", "Match"]
        session_type = c.selectbox("Type", stypes, index=stypes.index(_val(d, "session_type", "Training")),
                                   key=key("stype"))
        location = e_.text_input("Location", value=str(_val(d, "location", "")), key=key("loc"))

        st.subheader("2. Scores")
        st.caption(f"Maximum per series: {series_max}")
        cols = st.columns(n_series)
        scores = []
        for i in range(n_series):
            start = old_scores[i] if i < len(old_scores) else 0.0
            scores.append(cols[i].number_input(
                f"Series {i + 1}", 0.0, float(series_max), min(start, float(series_max)),
                step=0.1 if score_type == "Decimal" else 1.0, key=key(f"s{i}")))

        st.subheader("3. Time (minutes)")
        t = st.columns(5)
        live = t[0].number_input("Live fire", 0, 600, int(_val(d, "min_live_fire", 0)), key=key("live"))
        dry = t[1].number_input("Dry fire", 0, 600, int(_val(d, "min_dry_fire", 0)), key=key("dry"))
        phys = t[2].number_input("Physical", 0, 600, int(_val(d, "min_physical", 0)), key=key("phys"))
        ment = t[3].number_input("Mental", 0, 600, int(_val(d, "min_mental", 0)), key=key("ment"))
        admin = t[4].number_input("Equipment/admin", 0, 600, int(_val(d, "min_admin", 0)),
                                  key=key("admin"))

        st.subheader("4. Physical")
        p = st.columns(5)
        sleep = p[0].number_input("Sleep (hours)", 0.0, 14.0, float(_val(d, "sleep_hours", 7.0)),
                                  step=0.5, key=key("sleep"))
        energy = p[1].slider("Energy", 1, 10, int(_val(d, "energy", 6)), key=key("energy"))
        soreness = p[2].slider("Soreness", 1, 10, int(_val(d, "soreness", 3)), key=key("sore"))
        hr = p[3].number_input("Resting heart rate", 30, 120, int(_val(d, "resting_hr", 60)),
                               key=key("hr"))
        caffeine = p[4].number_input("Caffeine (cups)", 0, 10, int(_val(d, "caffeine_cups", 0)),
                                     key=key("caf"))
        meal_now = _val(d, "meals", MEALS[0])
        meal_list = _options(MEALS, meal_now)
        meals = st.selectbox("Meals today", meal_list, index=meal_list.index(meal_now), key=key("meals"))

        st.subheader("5. Mental")
        m = st.columns(3)
        focus = m[0].slider("Focus", 1, 10, int(_val(d, "focus", 6)), key=key("focus"))
        confidence = m[1].slider("Confidence", 1, 10, int(_val(d, "confidence", 6)), key=key("conf"))
        routine = m[2].slider("Stuck to shot routine", 1, 10, int(_val(d, "routine", 6)),
                              key=key("routine"))
        distractions = st.text_input("What distracted you?", value=str(_val(d, "distractions", "")),
                                     key=key("distr"))

        st.subheader("6. Emotional")
        e = st.columns(5)
        mood_b = e[0].slider("Mood before", 1, 10, int(_val(d, "mood_before", 6)), key=key("mb"))
        mood_a = e[1].slider("Mood after", 1, 10, int(_val(d, "mood_after", 6)), key=key("ma"))
        stress = e[2].slider("Stress", 1, 10, int(_val(d, "stress", 4)), key=key("stress"))
        nerves = e[3].slider("Nerves", 1, 10, int(_val(d, "nerves", 4)), key=key("nerves"))
        frustration = e[4].slider("Frustration", 1, 10, int(_val(d, "frustration", 3)), key=key("frus"))

        st.subheader("7. Notes and photos")
        notes = st.text_area("What worked? What to fix next time?", value=str(_val(d, "notes", "")),
                             key=key("notes"))
        photos = st.file_uploader("Photos from this session (optional)", type=["jpg", "jpeg", "png"],
                                  accept_multiple_files=True, key=key("photos"))

        submitted = st.form_submit_button(submit_label, type="primary")

    if not submitted:
        return None, None

    total = float(sum(scores))
    max_total = series_max * n_series
    entry = dict(
        session_date=session_date.isoformat(), discipline=discipline, session_type=session_type,
        location=location, score_type=score_type, shots_per_series=int(shots),
        series_scores=",".join(str(s) for s in scores),
        total_score=total, max_score=max_total,
        score_pct=round(total / max_total * 100, 2) if max_total else 0,
        avg_per_shot=round(total / (shots * n_series), 2),
        min_live_fire=live, min_dry_fire=dry, min_physical=phys, min_mental=ment, min_admin=admin,
        sleep_hours=sleep, energy=energy, soreness=soreness, resting_hr=hr,
        caffeine_cups=caffeine, meals=meals,
        focus=focus, confidence=confidence, routine=routine, distractions=distractions,
        mood_before=mood_b, mood_after=mood_a, stress=stress, nerves=nerves,
        frustration=frustration, notes=notes,
    )
    return entry, photos


# ---------------------------------------------------------------- page: log a session
def log_page():
    st.header("Log a session")
    entry, photos = session_form("new", clear=True)
    if entry:
        session_id = db.add_session(entry)
        save_photos(photos, session_id, entry["session_date"])
        pct = entry["score_pct"]
        st.success(f"Saved. Total {entry['total_score']:g} / {entry['max_score']:g} ({pct:.1f}%). "
                   f"Find it in the Logbook or on the Dashboard.")


# ---------------------------------------------------------------- shared pieces
def photo_grid(photos, prefix, allow_delete=False, columns=3):
    """Show photos in a grid. With allow_delete, each one gets a (confirmed) delete button."""
    cols = st.columns(columns)
    for i, p in enumerate(photos.itertuples()):
        with cols[i % columns], st.container(border=True):
            st.image(db.get_image(p.path), width="stretch")
            when = pd.to_datetime(p.photo_date).strftime("%d %b %Y")
            st.caption(f"{when}" + (f" - {p.caption}" if p.caption else ""))
            if pd.notna(p.session_date):
                st.caption(f"Session: {pd.to_datetime(p.session_date):%d %b %Y}, {p.discipline}")
            if allow_delete:
                flag = f"{prefix}_confirm_{p.id}"
                if st.session_state.get(flag):
                    st.warning("Delete this photo?")
                    y, n = st.columns(2)
                    if y.button("Yes", key=f"{prefix}_yes_{p.id}", type="primary"):
                        db.delete_photo(int(p.id))
                        st.session_state.pop(flag)
                        flash("Photo deleted.")
                        st.rerun()
                    if n.button("Cancel", key=f"{prefix}_no_{p.id}"):
                        st.session_state.pop(flag)
                        st.rerun()
                elif st.button("Delete", key=f"{prefix}_del_{p.id}"):
                    st.session_state[flag] = True
                    st.rerun()


def show_comments(athlete_id, session_id=None):
    """Feedback the coach has left for this athlete (or for one session)."""
    comments = db.load_comments(athlete_id)
    if session_id is not None:
        comments = comments[comments["session_id"] == session_id]
    if comments.empty:
        st.caption("No feedback yet.")
        return
    for c in comments.itertuples():
        with st.container(border=True):
            st.markdown(f"**{c.coach}** on the session of "
                        f"{pd.to_datetime(c.session_date):%d %b %Y} ({c.score_pct:.1f}%)")
            st.write(c.comment)


def show_dashboard(df):
    """Draw the charts for ONE athlete's sessions. Used by both athlete and coach pages."""
    disc = st.multiselect("Discipline", sorted(df["discipline"].unique()),
                          default=sorted(df["discipline"].unique()))
    df = df[df["discipline"].isin(disc)]
    if df.empty:
        st.warning("Pick at least one discipline.")
        return

    k = st.columns(4)
    k[0].metric("Sessions", len(df))
    k[1].metric("Average score", f"{df['score_pct'].mean():.1f}%")
    k[2].metric("Best score", f"{df['score_pct'].max():.1f}%")
    k[3].metric("Hours trained", f"{df[TIME_COLS].sum().sum() / 60:.1f}")

    fig = px.line(df, x="session_date", y="score_pct", markers=True,
                  title="Score over time (% of maximum)",
                  labels={"session_date": "", "score_pct": "Score %"})
    fig.update_traces(line_color=ACCENT, line_width=2, marker_size=8,
                      marker=dict(color=ACCENT, size=8, line=dict(color=SURFACE, width=2)))
    st.plotly_chart(style_chart(fig), width="stretch")

    left, right = st.columns(2)

    totals = df[TIME_COLS].sum().rename(lambda c: c.replace("min_", "").replace("_", " ").title())
    totals = totals.sort_values()
    fig = px.bar(x=totals.values / 60, y=totals.index, orientation="h",
                 title="Where my time goes (hours)", labels={"x": "Hours", "y": ""})
    fig.update_traces(marker_color=ACCENT)
    left.plotly_chart(style_chart(fig), width="stretch")

    factors = {"Sleep (hours)": "sleep_hours", "Focus": "focus", "Confidence": "confidence",
               "Stuck to routine": "routine", "Stress": "stress", "Nerves": "nerves",
               "Mood before": "mood_before", "Energy": "energy"}
    choice = right.selectbox("What affects my score?", list(factors))
    col = factors[choice]
    fig = px.scatter(df, x=col, y="score_pct", title=f"{choice} vs score",
                     labels={col: choice, "score_pct": "Score %"})
    fig.update_traces(marker=dict(color=ACCENT, size=10, line=dict(color=SURFACE, width=2)))
    if len(df) >= 3 and df[col].nunique() > 1:
        slope, intercept = np.polyfit(df[col], df["score_pct"], 1)
        xs = np.array([df[col].min(), df[col].max()])
        fig.add_scatter(x=xs, y=slope * xs + intercept, mode="lines",
                        line=dict(color=MUTED, dash="dash"), showlegend=False)
    right.plotly_chart(style_chart(fig), width="stretch")


# ---------------------------------------------------------------- page: dashboard
def dashboard_page():
    st.header(f"Dashboard: {my_name}")
    df = db.load_sessions(me)
    if df.empty:
        st.info("No sessions yet. Log one, or press 'Add 20 sample sessions' in the sidebar.")
        return
    show_dashboard(df)
    st.subheader("Coach feedback")
    show_comments(me)


# ---------------------------------------------------------------- page: logbook
def logbook_page():
    st.header(f"Logbook: {my_name}")
    df = db.load_sessions(me)
    if df.empty:
        st.info("No entries yet. Log a session first.")
        return
    df = df.sort_values(["session_date", "id"], ascending=False)

    table = pd.DataFrame({
        "Date": df["session_date"].dt.strftime("%d %b %Y"),
        "Discipline": df["discipline"],
        "Type": df["session_type"],
        "Score": [f"{t:g} / {m:g}" for t, m in zip(df["total_score"], df["max_score"])],
        "Score %": df["score_pct"].round(1),
        "Avg per shot": df["avg_per_shot"],
        "Training (min)": df[TIME_COLS].fillna(0).sum(axis=1).astype(int),
        "Mood": df["mood_before"].astype(str) + " to " + df["mood_after"].astype(str),
        "Notes": df["notes"].fillna(""),
    })
    st.dataframe(table, hide_index=True, width="stretch")

    st.divider()
    labels = {int(r.id): f"{r.session_date:%d %b %Y} - {r.discipline} - {r.session_type} - {r.score_pct:.1f}%"
              for r in df.itertuples()}
    session_id = st.selectbox("Open an entry", list(labels), format_func=labels.get, key="logbook_pick")
    row = df[df["id"] == session_id].iloc[0]

    st.subheader(f"{row['session_date']:%d %B %Y}")
    st.caption(f"{row['discipline']} - {row['session_type']}"
               + (f" - {row['location']}" if row["location"] else ""))
    series = [float(x) for x in str(row["series_scores"]).split(",") if x]
    st.write("Series: " + ", ".join(f"{s:g}" for s in series)
             + f"  |  Total {row['total_score']:g} / {row['max_score']:g}"
             + f"  |  {row['score_pct']:.1f}%  |  {row['avg_per_shot']:.2f} per shot")

    a, b, c, d = st.columns(4)
    a.markdown(f"**Time (min)**  \nLive fire: {row['min_live_fire']:g}  \nDry fire: {row['min_dry_fire']:g}  \n"
               f"Physical: {row['min_physical']:g}  \nMental: {row['min_mental']:g}  \n"
               f"Equipment/admin: {row['min_admin']:g}")
    b.markdown(f"**Physical**  \nSleep: {row['sleep_hours']:g} h  \nEnergy: {row['energy']:.0f}/10  \n"
               f"Soreness: {row['soreness']:.0f}/10  \nResting HR: {row['resting_hr']:.0f}  \n"
               f"Caffeine: {row['caffeine_cups']:.0f} cups  \nMeals: {row['meals']}")
    c.markdown(f"**Mental**  \nFocus: {row['focus']:.0f}/10  \nConfidence: {row['confidence']:.0f}/10  \n"
               f"Shot routine: {row['routine']:.0f}/10  \nDistractions: {row['distractions'] or 'none noted'}")
    d.markdown(f"**Emotional**  \nMood: {row['mood_before']:.0f} to {row['mood_after']:.0f}  \n"
               f"Stress: {row['stress']:.0f}/10  \nNerves: {row['nerves']:.0f}/10  \n"
               f"Frustration: {row['frustration']:.0f}/10")
    if row["notes"]:
        st.markdown(f"**Notes**  \n{row['notes']}")

    photos = db.load_photos(me, session_id=int(session_id))
    if not photos.empty:
        st.markdown("**Photos**")
        photo_grid(photos, f"lb{session_id}", allow_delete=False, columns=4)

    feedback = db.load_comments(me)
    if (feedback["session_id"] == session_id).any():
        st.markdown("**Coach feedback**")
        show_comments(me, session_id=int(session_id))

    st.divider()
    with st.expander("Edit this entry"):
        entry, new_photos = session_form(f"edit{session_id}", d=row.to_dict(), submit_label="Save changes")
        if entry:
            db.update_session(int(session_id), entry)
            save_photos(new_photos, int(session_id), entry["session_date"])
            flash("Entry updated.")
            st.rerun()

    if st.button("Delete this entry", key=f"del{session_id}"):
        st.session_state["confirm_delete"] = int(session_id)
        st.rerun()
    if st.session_state.get("confirm_delete") == session_id:
        st.warning("Delete this entry for good? Its coach feedback is removed too. "
                   "Its photos stay in your Photos page.")
        y, n, _ = st.columns([1, 1, 4])
        if y.button("Yes, delete", type="primary", key=f"yes{session_id}"):
            db.delete_session(int(session_id))
            st.session_state.pop("confirm_delete", None)
            st.session_state.pop("logbook_pick", None)
            flash("Entry deleted.")
            st.rerun()
        if n.button("Cancel", key=f"no{session_id}"):
            st.session_state.pop("confirm_delete", None)
            st.rerun()


# ---------------------------------------------------------------- page: photos
def photos_page():
    st.header(f"Photos: {my_name}")
    sessions = db.load_sessions(me).sort_values(["session_date", "id"], ascending=False)
    links = {0: "Not linked to a session"}
    links.update({int(r.id): f"{r.session_date:%d %b %Y} - {r.discipline} - {r.score_pct:.1f}%"
                  for r in sessions.head(60).itertuples()})

    with st.form("photo_form", clear_on_submit=True):
        files = st.file_uploader("Choose photos", type=["jpg", "jpeg", "png"],
                                 accept_multiple_files=True)
        c1, c2 = st.columns(2)
        photo_date = c1.date_input("Date", date.today())
        link = c2.selectbox("Link to a session (optional)", list(links), format_func=links.get)
        caption = st.text_input("Caption (optional)")
        go = st.form_submit_button("Add photos", type="primary")
    if go:
        if files:
            save_photos(files, link or None, photo_date.isoformat(), caption)
            flash(f"Added {len(files)} photo(s).")
            st.rerun()
        else:
            st.warning("Choose at least one photo first.")

    st.divider()
    photos = db.load_photos(me)
    if photos.empty:
        st.info("No photos yet. Add your first one above.")
        return
    photo_grid(photos, "gallery", allow_delete=True)


# ---------------------------------------------------------------- page: my coach (athletes)
def my_coach_page():
    st.header("My coach")
    st.write("Choose who can see your training. Only the coach you pick can view your sessions, "
             "photos and charts, and leave feedback. You can change or remove them at any time.")
    coaches = db.load_coaches()
    if coaches.empty:
        st.info("No coaches have created an account yet. Ask your coach to sign up as a Coach, "
                "then come back here.")
        return
    options = {"": "No coach (only me)"}
    options.update({row.id: row.full_name for row in coaches.itertuples()})
    current = me_profile.get("coach_id") or ""
    if current not in options:
        current = ""
    choice = st.selectbox("Share my training with", list(options), format_func=options.get,
                          index=list(options).index(current))
    if st.button("Save", type="primary"):
        db.set_my_coach(choice or None)
        auth.refresh_profile()
        flash("Coach updated.")
        st.rerun()


# ---------------------------------------------------------------- page: coach view
def coach_page():
    st.header("Coach view")
    base_url = (st.secrets.get("APP_URL") or st.context.url or "http://localhost:8501").split("?")[0].rstrip("/")
    with st.expander("Invite athletes"):
        st.write("Send this link to your athletes. When they create an account through it, "
                 "they are linked to you automatically.")
        st.code(f"{base_url}/?invite={me}", language=None)
    squad = db.load_squad()
    if squad.empty:
        st.info(f"No athletes yet. Athletes link themselves to you from their 'My coach' page. "
                f"Ask them to choose **{my_name}**.")
        return
    name_of = dict(zip(squad["id"], squad["full_name"]))
    everything = db.load_sessions()

    rows = []
    for athlete_id, name in name_of.items():
        group = everything[everything["athlete_id"] == athlete_id]
        if group.empty:
            rows.append({"Athlete": name, "Status": "No sessions yet", "Sessions": 0,
                         "Avg score %": None, "Change (last 3 vs before)": None,
                         "Sleep (h, recent)": None, "Stress (recent)": None,
                         "Last session": "", "_flags": -1})
            continue
        s = insights.summarize(group)
        rows.append({
            "Athlete": name,
            "Status": ("Needs attention: " + "; ".join(s["flags"])) if s["flags"] else "On track",
            "Sessions": s["sessions"],
            "Avg score %": round(s["avg_score"], 1),
            "Change (last 3 vs before)": None if s["change"] is None else round(s["change"], 1),
            "Sleep (h, recent)": round(s["sleep"], 1),
            "Stress (recent)": round(s["stress"], 1),
            "Last session": f"{s['last_session']:%d %b %Y}",
            "_flags": len(s["flags"]),
        })
    table = pd.DataFrame(rows).sort_values("_flags", ascending=False).drop(columns="_flags")
    st.subheader("Squad overview")
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption(f"Flags: scores down {insights.DROP_POINTS:g}+ points (last {insights.RECENT} "
               f"sessions vs the {insights.RECENT} before), average sleep under "
               f"{insights.LOW_SLEEP:g} h, or average stress above {insights.HIGH_STRESS:g}.")

    st.divider()
    athlete_id = st.selectbox("Open an athlete", list(name_of), format_func=name_of.get)
    df = everything[everything["athlete_id"] == athlete_id]
    st.header(name_of[athlete_id])
    if df.empty:
        st.info("This athlete has not logged any sessions yet.")
        return
    show_dashboard(df)

    photos = db.load_photos(athlete_id)
    if not photos.empty:
        with st.expander(f"Practice photos ({len(photos)})"):
            photo_grid(photos, "coach", allow_delete=False)

    st.subheader("Leave feedback")
    newest_first = df.sort_values("session_date", ascending=False)
    labels = {int(r.id): f"{r.session_date:%d %b %Y} - {r.discipline} - {r.score_pct:.1f}%"
              for r in newest_first.itertuples()}
    session_id = st.selectbox("Which session?", list(labels), format_func=labels.get)
    with st.form("comment_form", clear_on_submit=True):
        text = st.text_area("Your feedback")
        sent = st.form_submit_button("Send feedback", type="primary")
    if sent and text.strip():
        db.add_comment(session_id, text.strip())
        st.success("Feedback saved. The athlete will see it on their dashboard and logbook.")
    st.subheader("Feedback so far")
    show_comments(athlete_id)


# ---------------------------------------------------------------- route to the chosen page
try:
    if page == "Log a session":
        log_page()
    elif page == "Logbook":
        logbook_page()
    elif page == "Dashboard":
        dashboard_page()
    elif page == "Photos":
        photos_page()
    elif page == "My coach":
        my_coach_page()
    else:
        coach_page()
except Exception as err:
    # A login only lasts a while. If it has run out, send the person back to the login screen.
    if "JWT" in str(err) or "expired" in str(err).lower():
        auth.sign_out()
        st.rerun()
    raise