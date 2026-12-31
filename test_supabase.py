"""test_supabase.py - checks that the security locks really work.

Run it with:  python test_supabase.py
It creates three test users (a coach, her athlete, and a stranger) and checks who can see what.
"""
import time
import tomllib

from supabase import create_client

secrets = tomllib.load(open(".streamlit/secrets.toml", "rb"))
URL, KEY = secrets["SUPABASE_URL"], secrets["SUPABASE_KEY"]

stamp = int(time.time())
PASSWORD = "Test-password-12345"
results = []


def check(label, passed):
    results.append(passed)
    print(("PASS  " if passed else "FAIL  ") + label)


def make_user(name, role, coach_id=None):
    """Create an account, log in, and return (logged-in client, user id)."""
    sb = create_client(URL, KEY)
    email = f"{name.lower()}{stamp}@example.com"
    data = {"full_name": name, "role": role}
    if coach_id:
        data["coach_id"] = coach_id
    sb.auth.sign_up({"email": email, "password": PASSWORD, "options": {"data": data}})
    try:
        login = sb.auth.sign_in_with_password({"email": email, "password": PASSWORD})
    except Exception as err:
        raise SystemExit(f"\nCould not log in {name}: {err}\n"
                         "If it says 'Email not confirmed', turn OFF 'Confirm email' in "
                         "Supabase > Authentication > Sign In / Providers > Email.")
    return sb, login.user.id


def refused(action):
    """True if the database refused the action (which is what we want for forbidden things)."""
    try:
        action()
        return False
    except Exception:
        return True


print("Creating test users...")
coach, coach_id = make_user("TestCoach", "coach")
athlete, athlete_id = make_user("TestAthlete", "athlete", coach_id)
stranger, _ = make_user("TestStranger", "athlete")

print("\n-- Profiles --")
mine = athlete.table("profiles").select("*").eq("id", athlete_id).execute().data
check("Athlete has a profile with role 'athlete'", len(mine) == 1 and mine[0]["role"] == "athlete")
check("Athlete's coach is linked", mine[0]["coach_id"] == coach_id)

print("\n-- Sessions --")
row = {"session_date": "2026-12-22", "discipline": "10m Air Rifle", "session_type": "Training",
       "total_score": 550, "max_score": 600, "score_pct": 91.67}
saved = athlete.table("sessions").insert(row).execute().data
check("Athlete can save a session", len(saved) == 1)
session_id = saved[0]["id"]
check("Athlete sees their own session", len(athlete.table("sessions").select("id").execute().data) == 1)
check("Coach sees their athlete's session", len(coach.table("sessions").select("id").execute().data) == 1)
check("Stranger sees NO sessions", len(stranger.table("sessions").select("id").execute().data) == 0)
check("Stranger cannot edit it",
      len(stranger.table("sessions").update({"notes": "hacked"}).eq("id", session_id).execute().data) == 0)
check("Stranger cannot delete it",
      len(stranger.table("sessions").delete().eq("id", session_id).execute().data) == 0)

print("\n-- Feedback --")
check("Coach can leave feedback",
      len(coach.table("comments").insert({"session_id": session_id, "comment": "Nice work"}).execute().data) == 1)
check("Athlete sees the feedback", len(athlete.table("comments").select("id").execute().data) == 1)
check("Stranger sees NO feedback", len(stranger.table("comments").select("id").execute().data) == 0)
check("Athlete cannot write feedback",
      refused(lambda: athlete.table("comments").insert({"session_id": session_id, "comment": "x"}).execute()))
check("Stranger cannot write feedback",
      refused(lambda: stranger.table("comments").insert({"session_id": session_id, "comment": "x"}).execute()))

print("\n-- Roles --")
check("Athlete cannot promote themselves to coach",
      refused(lambda: athlete.table("profiles").update({"role": "coach"}).eq("id", athlete_id).execute()))

print("\n-- Cleanup --")
athlete.table("sessions").delete().eq("id", session_id).execute()
print("Test session deleted (its feedback goes with it).")
print("Test users remain: delete them in Supabase > Authentication > Users (they start with 'Test').")

print(f"\n{sum(results)} of {len(results)} checks passed.")
print("ALL GOOD - the locks work." if all(results) else "Something is wrong - send me this output.")