"""test_photos.py - checks that the PHOTO locks work (run it after schema_photos.sql).

Run it with:  python test_photos.py
"""
import io
import time
import tomllib

from PIL import Image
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
    sb = create_client(URL, KEY)
    email = f"{name.lower()}{stamp}@example.com"
    data = {"full_name": name, "role": role}
    sb.auth.sign_up({"email": email, "password": PASSWORD, "options": {"data": data}})
    login = sb.auth.sign_in_with_password({"email": email, "password": PASSWORD})
    if coach_id:  # athletes choose their own coach
        sb.table("profiles").update({"coach_id": coach_id}).eq("id", login.user.id).execute()
    return sb, login.user.id


def refused(action):
    try:
        action()
        return False
    except Exception:
        return True


def can_download(sb, path):
    try:
        return len(sb.storage.from_("photos").download(path)) > 0
    except Exception:
        return False


buf = io.BytesIO()
Image.new("RGB", (60, 40), (150, 110, 230)).save(buf, "JPEG")
picture = buf.getvalue()

print("Creating test users...")
coach, coach_id = make_user("PhotoCoach", "coach")
athlete, athlete_id = make_user("PhotoAthlete", "athlete", coach_id)
stranger, stranger_id = make_user("PhotoStranger", "athlete")

mine = f"{athlete_id}/test.jpg"
print("\n-- Photos --")
athlete.storage.from_("photos").upload(mine, picture, {"content-type": "image/jpeg"})
row = athlete.table("photos").insert({"photo_date": "2026-12-22", "caption": "test", "path": mine}).execute().data
check("Athlete can upload a photo and record it", len(row) == 1)
check("Athlete can view their photo", can_download(athlete, mine))
check("Coach can view their athlete's photo", can_download(coach, mine))
check("Stranger CANNOT view the photo", not can_download(stranger, mine))
check("Coach sees the photo's index card", len(coach.table("photos").select("id").execute().data) == 1)
check("Stranger sees NO index cards", len(stranger.table("photos").select("id").execute().data) == 0)
check("Stranger cannot upload into the athlete's folder",
      refused(lambda: stranger.storage.from_("photos").upload(
          f"{athlete_id}/evil.jpg", picture, {"content-type": "image/jpeg"})))
check("Coach cannot upload into the athlete's folder",
      refused(lambda: coach.storage.from_("photos").upload(
          f"{athlete_id}/evil2.jpg", picture, {"content-type": "image/jpeg"})))

print("\n-- Cleanup --")
athlete.storage.from_("photos").remove([mine])
athlete.table("photos").delete().eq("id", row[0]["id"]).execute()
print("Test photo deleted. Test users remain: delete them in Supabase > Authentication > Users.")

print(f"\n{sum(results)} of {len(results)} checks passed.")
print("ALL GOOD - the photo locks work." if all(results) else "Something is wrong - send me this output.")