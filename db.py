"""db.py - the PANTRY, now stored in Supabase. Everything about saving and loading data lives here.

Every call goes through the logged-in person's connection, so Supabase's locks decide
what they may see: athletes get their own data, coaches get their athletes' data.
"""
import io
import uuid
from datetime import datetime

import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

import auth

SESSION_COLUMNS = [
    "id", "athlete_id", "session_date", "discipline", "session_type", "location", "score_type",
    "shots_per_series", "series_scores", "total_score", "max_score", "score_pct", "avg_per_shot",
    "min_live_fire", "min_dry_fire", "min_physical", "min_mental", "min_admin",
    "sleep_hours", "energy", "soreness", "resting_hr", "caffeine_cups", "meals",
    "focus", "confidence", "routine", "distractions",
    "mood_before", "mood_after", "stress", "nerves", "frustration", "notes", "created_at"]
COMMENT_COLUMNS = ["session_id", "created_at", "coach", "comment", "session_date", "score_pct"]
PHOTO_COLUMNS = ["id", "session_id", "photo_date", "caption", "path", "session_date", "discipline"]


def _sb():
    return auth.client()


# ---------------------------------------------------------------- sessions
def load_sessions(athlete_id=None) -> pd.DataFrame:
    """Sessions as a table. athlete_id=None means 'everything I am allowed to see'."""
    query = _sb().table("sessions").select("*")
    if athlete_id:
        query = query.eq("athlete_id", athlete_id)
    rows = query.order("session_date").execute().data
    df = pd.DataFrame(rows, columns=None if rows else SESSION_COLUMNS)
    df["session_date"] = pd.to_datetime(df["session_date"])
    return df


def add_session(entry: dict):
    """Save one session and return its id. (The database fills in who owns it.)"""
    return _sb().table("sessions").insert(entry).execute().data[0]["id"]


def add_sessions(entries: list):
    """Save several sessions in one go."""
    _sb().table("sessions").insert(entries).execute()


def update_session(session_id: int, entry: dict):
    _sb().table("sessions").update(entry).eq("id", session_id).execute()


def delete_session(session_id: int):
    """Delete a session. Its feedback goes with it; its photos are kept (just unlinked)."""
    _sb().table("sessions").delete().eq("id", session_id).execute()


# ---------------------------------------------------------------- coach feedback
def add_comment(session_id: int, text: str):
    _sb().table("comments").insert({"session_id": session_id, "comment": text}).execute()


def load_comments(athlete_id) -> pd.DataFrame:
    """All feedback on one athlete's sessions, newest first."""
    sessions = load_sessions(athlete_id)
    if sessions.empty:
        return pd.DataFrame(columns=COMMENT_COLUMNS)
    rows = (_sb().table("comments").select("*")
            .in_("session_id", [int(i) for i in sessions["id"]])
            .order("created_at", desc=True).execute().data)
    if not rows:
        return pd.DataFrame(columns=COMMENT_COLUMNS)
    comments = pd.DataFrame(rows)
    coach_ids = sorted(set(comments["coach_id"]))
    names = _sb().table("profiles").select("id, full_name").in_("id", coach_ids).execute().data
    name_of = {p["id"]: p["full_name"] for p in names}
    comments["coach"] = comments["coach_id"].map(name_of).fillna("Coach")
    comments = comments.merge(
        sessions[["id", "session_date", "score_pct"]].rename(columns={"id": "session_id"}),
        on="session_id")
    return comments[COMMENT_COLUMNS]


# ---------------------------------------------------------------- people
def load_coaches() -> pd.DataFrame:
    rows = _sb().table("profiles").select("id, full_name").eq("role", "coach").execute().data
    return pd.DataFrame(rows, columns=None if rows else ["id", "full_name"])


def load_squad() -> pd.DataFrame:
    """The athletes who have chosen me as their coach."""
    rows = (_sb().table("profiles").select("id, full_name")
            .eq("coach_id", auth.profile()["id"]).order("full_name").execute().data)
    return pd.DataFrame(rows, columns=None if rows else ["id", "full_name"])


def set_my_coach(coach_id):
    """Choose who can see my training (None = nobody)."""
    _sb().table("profiles").update({"coach_id": coach_id}).eq("id", auth.profile()["id"]).execute()


# ---------------------------------------------------------------- photos
def _shrink(data: bytes) -> bytes:
    """Make a photo web-sized (max 1600 px, JPEG) so storage stays small."""
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img)  # fix phone photos that are rotated
    img = img.convert("RGB")
    img.thumbnail((1600, 1600))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85, optimize=True)
    return out.getvalue()


def add_photo(session_id, photo_date: str, caption: str, data: bytes):
    """Upload a photo to storage, then record it. session_id can be None."""
    me = auth.profile()["id"]
    path = f"{me}/{uuid.uuid4().hex}.jpg"   # each athlete gets their own folder
    bucket = _sb().storage.from_("photos")
    bucket.upload(path, _shrink(data), {"content-type": "image/jpeg"})
    try:
        _sb().table("photos").insert({"session_id": session_id, "photo_date": photo_date,
                                      "caption": caption, "path": path}).execute()
    except Exception:
        bucket.remove([path])  # don't leave an orphan file behind
        raise


def load_photos(athlete_id, session_id=None) -> pd.DataFrame:
    """An athlete's photos, newest first (optionally only one session's)."""
    query = _sb().table("photos").select("*").eq("athlete_id", athlete_id)
    if session_id is not None:
        query = query.eq("session_id", int(session_id))
    rows = query.order("photo_date", desc=True).order("id", desc=True).execute().data
    if not rows:
        return pd.DataFrame(columns=PHOTO_COLUMNS)
    photos = pd.DataFrame(rows)
    photos["session_id"] = pd.to_numeric(photos["session_id"])  # empty links become NaN
    sessions = load_sessions(athlete_id)[["id", "session_date", "discipline"]]
    photos = photos.merge(sessions.rename(columns={"id": "session_id"}), on="session_id", how="left")
    return photos[PHOTO_COLUMNS]


def delete_photo(photo_id: int):
    rows = _sb().table("photos").select("path").eq("id", photo_id).execute().data
    if rows:
        _sb().storage.from_("photos").remove([rows[0]["path"]])
    _sb().table("photos").delete().eq("id", photo_id).execute()


@st.cache_data(show_spinner=False, max_entries=300)
def _download(_sb_client, user_id, path):
    return _sb_client.storage.from_("photos").download(path)


def get_image(path: str) -> bytes:
    """The picture itself (remembered after the first download so pages load fast)."""
    return _download(_sb(), auth.profile()["id"], path)