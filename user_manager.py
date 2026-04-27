"""
Gestionnaire d'utilisateurs partagé entre le bot principal et le bot d'enrôlement.
Stocké dans authorized_users.json — synchronisé en temps réel.
"""

import json
import os
from datetime import datetime

USERS_FILE = "authorized_users.json"


def _load() -> dict:
    if not os.path.exists(USERS_FILE):
        data = {"authorized": {}, "pending": {}, "banned": {}, "restricted": {}}
        _save(data)
        return data
    data = json.load(open(USERS_FILE, "r", encoding="utf-8"))
    if "restricted" not in data:
        data["restricted"] = {}
        _save(data)
    return data


def _save(data: dict):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _now():
    return datetime.now().strftime("%d/%m/%Y %H:%M")


# ─── Lecture ──────────────────────────────────────────────────────────────────

def get_authorized_ids() -> list[int]:
    return [int(uid) for uid in _load()["authorized"].keys()]

def is_authorized(uid: int) -> bool:
    return str(uid) in _load()["authorized"]

def is_pending(uid: int) -> bool:
    return str(uid) in _load()["pending"]

def is_banned(uid: int) -> bool:
    return str(uid) in _load()["banned"]

def is_restricted(uid: int) -> bool:
    return str(uid) in _load()["restricted"]

def get_all_users() -> dict:
    return _load()

def get_user_info(uid: int) -> dict | None:
    data = _load()
    sid = str(uid)
    for section in ("authorized", "pending", "banned", "restricted"):
        if sid in data[section]:
            return {**data[section][sid], "status": section}
    return None

def get_user_stats(uid: int) -> dict:
    data = _load()
    sid = str(uid)
    for section in ("authorized", "restricted"):
        if sid in data[section]:
            u = data[section][sid]
            return {
                "total_achats": u.get("total_achats", 0),
                "total_declines": u.get("total_declines", 0),
                "last_number": u.get("last_number", None),
                "last_activity": u.get("last_activity", None),
            }
    return {"total_achats": 0, "total_declines": 0, "last_number": None, "last_activity": None}


# ─── Stats ────────────────────────────────────────────────────────────────────

def increment_achats(uid: int, number: str):
    data = _load()
    sid = str(uid)
    for section in ("authorized", "restricted"):
        if sid in data[section]:
            data[section][sid]["total_achats"] = data[section][sid].get("total_achats", 0) + 1
            data[section][sid]["last_number"] = number
            data[section][sid]["last_activity"] = _now()
            _save(data)
            return

def increment_declines(uid: int):
    data = _load()
    sid = str(uid)
    for section in ("authorized", "restricted"):
        if sid in data[section]:
            data[section][sid]["total_declines"] = data[section][sid].get("total_declines", 0) + 1
            data[section][sid]["last_activity"] = _now()
            _save(data)
            return


# ─── Écriture ─────────────────────────────────────────────────────────────────

def add_pending(uid: int, username: str, first_name: str) -> bool:
    data = _load()
    sid = str(uid)
    if sid in data["authorized"] or sid in data["banned"] or sid in data["restricted"]:
        return False
    data["pending"][sid] = {
        "uid": uid,
        "username": username or "",
        "first_name": first_name or "",
        "requested_at": _now(),
        "total_achats": 0,
        "total_declines": 0,
        "last_number": None,
        "last_activity": None,
    }
    _save(data)
    return True


def approve_user(uid: int) -> dict | None:
    data = _load()
    sid = str(uid)
    if sid not in data["pending"]:
        return None
    user = data["pending"].pop(sid)
    user["approved_at"] = _now()
    data["authorized"][sid] = user
    _save(data)
    return user


def reject_user(uid: int) -> dict | None:
    data = _load()
    sid = str(uid)
    if sid not in data["pending"]:
        return None
    user = data["pending"].pop(sid)
    _save(data)
    return user


def remove_user(uid: int) -> dict | None:
    data = _load()
    sid = str(uid)
    if sid not in data["authorized"]:
        return None
    user = data["authorized"].pop(sid)
    user["removed_at"] = _now()
    _save(data)
    return user


def restrict_user(uid: int, reason: str = "") -> dict | None:
    """Restreint un agent : peut voir le bot mais ne peut plus demander de numéros."""
    data = _load()
    sid = str(uid)
    user = None
    if sid in data["authorized"]:
        user = data["authorized"].pop(sid)
    elif sid in data["restricted"]:
        return data["restricted"][sid]
    if user is None:
        return None
    user["restricted_at"] = _now()
    user["restrict_reason"] = reason or "Restriction manuelle"
    data["restricted"][sid] = user
    _save(data)
    return user


def unrestrict_user(uid: int) -> dict | None:
    """Lève la restriction — remet l'utilisateur en autorisé."""
    data = _load()
    sid = str(uid)
    if sid not in data["restricted"]:
        return None
    user = data["restricted"].pop(sid)
    user.pop("restricted_at", None)
    user.pop("restrict_reason", None)
    user["approved_at"] = _now()
    data["authorized"][sid] = user
    _save(data)
    return user


def ban_user(uid: int) -> dict | None:
    data = _load()
    sid = str(uid)
    user = None
    for section in ("authorized", "pending", "restricted"):
        if sid in data[section]:
            user = data[section].pop(sid)
            break
    if user is None:
        user = {"uid": uid, "username": "", "first_name": "Inconnu", "total_achats": 0}
    user["banned_at"] = _now()
    data["banned"][sid] = user
    _save(data)
    return user


def unban_user(uid: int) -> dict | None:
    data = _load()
    sid = str(uid)
    if sid not in data["banned"]:
        return None
    user = data["banned"].pop(sid)
    _save(data)
    return user


def get_leaderboard() -> list[dict]:
    """Liste des agents triés par nombre d'achats décroissant."""
    data = _load()
    users = []
    for section in ("authorized", "restricted"):
        for sid, u in data[section].items():
            users.append({
                "uid": int(sid),
                "first_name": u.get("first_name", "Inconnu"),
                "username": u.get("username", ""),
                "total_achats": u.get("total_achats", 0),
                "total_declines": u.get("total_declines", 0),
                "last_activity": u.get("last_activity"),
                "last_number": u.get("last_number"),
                "status": section,
                "restrict_reason": u.get("restrict_reason", ""),
            })
    return sorted(users, key=lambda x: x["total_achats"], reverse=True)
