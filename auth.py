"""auth.py - the SECURITY DESK. Signing up, logging in, and remembering who you are."""
import json
import uuid
from urllib.parse import unquote

import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client

COOKIE = "tracker_login"   # the name of the little "ticket" kept in the browser
REMEMBER_DAYS = 30


def client():
    """The connection to Supabase. Each browser visit gets its own (so logins never mix)."""
    if "sb" not in st.session_state:
        st.session_state["sb"] = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    return st.session_state["sb"]


def _load_profile(user_id):
    rows = client().table("profiles").select("*").eq("id", user_id).execute().data
    return rows[0] if rows else None


def _finish_login(user_id, remember):
    profile = _load_profile(user_id)
    if profile is None:
        raise ValueError("This account has no profile. Ask for help (see the setup steps).")
    st.session_state["profile"] = profile
    st.session_state["remember"] = remember
    st.session_state["restore_tried"] = True


def sign_in(email, password, remember=True):
    result = client().auth.sign_in_with_password({"email": email, "password": password})
    _finish_login(result.user.id, remember)


def sign_up(email, password, full_name, role, coach_id=None, remember=True):
    """Create an account. coach_id comes from an invite link (athletes only)."""
    data = {"full_name": full_name, "role": role}
    if coach_id and role == "athlete":
        try:
            data["coach_id"] = str(uuid.UUID(coach_id))
        except ValueError:
            pass  # a broken invite link: just sign up without it
    credentials = {"email": email, "password": password, "options": {"data": data}}
    try:
        client().auth.sign_up(credentials)
    except Exception:
        if "coach_id" not in data:
            raise
        data.pop("coach_id")  # the coach in the invite link doesn't exist: sign up without it
        client().auth.sign_up(credentials)
    sign_in(email, password, remember)


def sign_out():
    try:
        client().auth.sign_out()
    except Exception:
        pass
    for key in ("sb", "profile", "remember"):
        st.session_state.pop(key, None)
    st.session_state["restore_tried"] = True   # don't log straight back in from the old ticket
    st.session_state["forget_cookie"] = True


def profile():
    """Who is logged in right now (a dictionary), or None."""
    return st.session_state.get("profile")


def refresh_profile():
    p = profile()
    if p:
        st.session_state["profile"] = _load_profile(p["id"])


# ---------------------------------------------------------------- remember me
def _set_cookie(value, days):
    """Write (or, with an empty value, erase) the ticket in the browser."""
    max_age = days * 86400 if value else 0
    components.html(
        f"""<script>
        const p = window.parent;
        const secure = p.location.protocol === 'https:' ? '; Secure' : '';
        p.document.cookie = '{COOKIE}=' + encodeURIComponent({json.dumps(value or "")})
            + '; path=/; max-age={max_age}; SameSite=Lax' + secure;
        </script>""",
        height=0,
    )


def _restore():
    """Page was reloaded or reopened: trade the saved ticket for a fresh login."""
    if profile() is not None or st.session_state.get("restore_tried"):
        return
    st.session_state["restore_tried"] = True
    ticket = st.context.cookies.get(COOKIE)
    if not ticket:
        return
    try:
        result = client().auth.refresh_session(unquote(ticket))
        _finish_login(result.user.id, True)
    except Exception:
        st.session_state.pop("sb", None)           # the ticket is old or invalid:
        st.session_state["forget_cookie"] = True   # throw it away and show the login screen


def start():
    """Call this once at the top of every page run. Handles remember-me quietly."""
    _restore()
    if profile() is not None:
        session = None
        try:
            session = client().auth.get_session()   # also renews the login if it is about to expire
        except Exception:
            pass
        if st.session_state.get("remember") and session is not None:
            _set_cookie(session.refresh_token, REMEMBER_DAYS)   # keep the ticket up to date
        elif not st.session_state.get("remember"):
            _set_cookie("", 0)
    elif st.session_state.get("forget_cookie"):
        _set_cookie("", 0)