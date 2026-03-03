"""Oura Ring API v2 client — readiness, sleep, activity data."""

import json
import logging
import os
from datetime import date
from pathlib import Path

import httpx

from . import db
from .config import OURA_TOKEN, OURA_CLIENT_ID, OURA_CLIENT_SECRET, BASE_DIR

log = logging.getLogger("adapfit.oura")

BASE_URL = "https://api.ouraring.com/v2/usercollection"
AUTH_URL = "https://cloud.ouraring.com/oauth/authorize"
TOKEN_URL = "https://api.ouraring.com/oauth/token"
REDIRECT_URI = "http://localhost:8002/oura/callback"
SCOPES = "daily heartrate session personal email"

# Runtime token — starts from .env.local, updated after OAuth
_token = OURA_TOKEN


def _get_token() -> str:
    return _token


def _set_token(token: str) -> None:
    global _token
    _token = token
    # Also persist to .env.local so it survives restarts
    env_path = BASE_DIR / ".env.local"
    lines = env_path.read_text().splitlines()
    new_lines = []
    found = False
    for line in lines:
        if line.startswith("OURA_TOKEN="):
            new_lines.append(f"OURA_TOKEN={token}")
            found = True
        else:
            new_lines.append(line)
    if not found:
        new_lines.append(f"OURA_TOKEN={token}")
    env_path.write_text("\n".join(new_lines) + "\n")
    log.info("Oura token saved to .env.local")


def _headers() -> dict:
    return {"Authorization": f"Bearer {_get_token()}"}


def is_configured() -> bool:
    return bool(_get_token())


def get_authorize_url() -> str:
    """Get the OAuth2 authorization URL to redirect the user to."""
    return (
        f"{AUTH_URL}?client_id={OURA_CLIENT_ID}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&response_type=code"
        f"&scope={SCOPES}"
    )


def exchange_code(code: str) -> str | None:
    """Exchange an authorization code for an access token."""
    try:
        resp = httpx.post(
            TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT_URI,
                "client_id": OURA_CLIENT_ID,
                "client_secret": OURA_CLIENT_SECRET,
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        token = data.get("access_token")
        if token:
            _set_token(token)
            log.info("Oura OAuth token obtained successfully")
            return token
        log.error("No access_token in response: %s", data)
        return None
    except Exception as e:
        log.error("Oura token exchange failed: %s", e)
        return None


def _fetch(endpoint: str, date_str: str) -> dict | None:
    """Fetch a single day's data from Oura API."""
    if not _get_token():
        return None
    try:
        resp = httpx.get(
            f"{BASE_URL}/{endpoint}",
            params={"start_date": date_str, "end_date": date_str},
            headers=_headers(),
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get("data", [])
        return items[0] if items else None
    except Exception as e:
        log.warning("Oura %s fetch failed: %s", endpoint, e)
        return None


def get_daily_data(date_str: str = None) -> dict:
    """Get readiness, sleep, and activity for a date. Uses cache."""
    if not date_str:
        date_str = date.today().isoformat()

    # Check cache
    with db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM oura_cache WHERE date=?", (date_str,)
        ).fetchone()
    if row:
        return {
            "date": date_str,
            "readiness_score": row["readiness_score"],
            "sleep_score": row["sleep_score"],
            "activity_score": row["activity_score"],
            "cached": True,
        }

    if not _get_token():
        return {"date": date_str, "readiness_score": None, "sleep_score": None, "activity_score": None}

    # Fetch from API
    readiness = _fetch("daily_readiness", date_str)
    sleep = _fetch("daily_sleep", date_str)
    activity = _fetch("daily_activity", date_str)

    readiness_score = readiness.get("score") if readiness else None
    sleep_score = sleep.get("score") if sleep else None
    activity_score = activity.get("score") if activity else None

    # Cache
    with db.connect() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO oura_cache
               (date, readiness_score, readiness_json, sleep_score, sleep_json, activity_score, activity_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (date_str, readiness_score, json.dumps(readiness),
             sleep_score, json.dumps(sleep),
             activity_score, json.dumps(activity)),
        )

    return {
        "date": date_str,
        "readiness_score": readiness_score,
        "sleep_score": sleep_score,
        "activity_score": activity_score,
    }


def get_readiness_score(date_str: str = None) -> int | None:
    """Get just the readiness score for workout intensity adjustment."""
    data = get_daily_data(date_str)
    score = data.get("readiness_score")

    # Fall back to yesterday if today not available
    if score is None and date_str is None:
        from datetime import timedelta
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        data = get_daily_data(yesterday)
        score = data.get("readiness_score")

    return score
