"""sample_data.py - makes realistic PRETEND sessions for demos and testing."""
import random
import zlib
from datetime import date, timedelta


def make_sessions(name, n=20, base=90.0, trend=0.08, sleep_mean=7.0, stress_mean=5.0):
    """Return a list of n pretend sessions (as dictionaries).

    base = starting score %, trend = change per session,
    sleep_mean / stress_mean = this athlete's typical sleep and stress.
    """
    rng = random.Random(zlib.crc32(name.encode()))  # same name -> same pretend data
    sessions = []
    for i in range(n):
        d = date.today() - timedelta(days=(n - i) * 3)
        sleep = round(min(9.5, max(4.0, rng.gauss(sleep_mean, 0.8))), 1)
        focus = rng.randint(4, 9)
        stress = int(min(10, max(1, round(rng.gauss(stress_mean, 1.2)))))
        # Scores loosely depend on sleep, focus and stress, plus the athlete's trend
        score = base + i * trend + (sleep - 7) * 0.6 + (focus - 6) * 0.5 - (stress - 5) * 0.4
        series = [int(min(100, max(70, round(score + rng.uniform(-2, 2))))) for _ in range(6)]
        total = sum(series)
        sessions.append(dict(
            session_date=d.isoformat(), discipline="10m Air Rifle",
            session_type=rng.choice(["Training", "Training", "Match"]),
            location="Home range", score_type="Integer", shots_per_series=10,
            series_scores=",".join(str(x) for x in series),
            total_score=total, max_score=600, score_pct=round(total / 6, 2),
            avg_per_shot=round(total / 60, 2),
            min_live_fire=rng.randint(30, 90), min_dry_fire=rng.randint(10, 40),
            min_physical=rng.randint(0, 45), min_mental=rng.randint(0, 20),
            min_admin=rng.randint(5, 20),
            sleep_hours=sleep, energy=rng.randint(4, 9), soreness=rng.randint(1, 6),
            resting_hr=rng.randint(55, 72), caffeine_cups=rng.randint(0, 3),
            meals=rng.choice(["Ate well", "Light meal", "Skipped"]),
            focus=focus, confidence=rng.randint(4, 9), routine=rng.randint(4, 9),
            distractions="", mood_before=rng.randint(4, 9), mood_after=rng.randint(4, 9),
            stress=stress, nerves=rng.randint(2, 8), frustration=rng.randint(1, 7),
            notes="Sample session",
        ))
    return sessions