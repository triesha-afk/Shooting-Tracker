"""insights.py - the COACH'S EYES. Simple rules that spot athletes who need attention.

Change the three numbers below to change the rules. Nothing else needs touching.
"""

RECENT = 3          # "recent" means the last 3 sessions
DROP_POINTS = 1.0   # flag if the last 3 scores average this many points below the 3 before
LOW_SLEEP = 6.0     # flag if recent average sleep is under this many hours
HIGH_STRESS = 7.0   # flag if recent average stress is above this (1-10 scale)


def summarize(df):
    """Take ONE athlete's sessions (a table) and return a small summary."""
    df = df.sort_values("session_date")
    recent = df.tail(RECENT)

    # Compare the last 3 sessions with the 3 before them (needs at least 6 sessions)
    change = None
    if len(df) >= 2 * RECENT:
        before = df.iloc[-2 * RECENT:-RECENT]
        change = recent["score_pct"].mean() - before["score_pct"].mean()

    sleep = recent["sleep_hours"].mean()
    stress = recent["stress"].mean()

    flags = []
    if change is not None and change <= -DROP_POINTS:
        flags.append(f"Scores falling ({change:+.1f} pts)")
    if sleep < LOW_SLEEP:
        flags.append(f"Low sleep ({sleep:.1f} h)")
    if stress > HIGH_STRESS:
        flags.append(f"High stress ({stress:.1f})")

    return {
        "sessions": len(df),
        "avg_score": df["score_pct"].mean(),
        "change": change,
        "sleep": sleep,
        "stress": stress,
        "last_session": df["session_date"].max(),
        "flags": flags,
    }