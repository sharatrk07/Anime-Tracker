"""Account handling: salted PBKDF2 password hashes stored in Firestore `accounts/{username}`."""
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timezone

ITERATIONS = 200_000
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
MIN_PASSWORD = 6


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt, digest = stored.split("$")
        check = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations)).hex()
        return hmac.compare_digest(check, digest)
    except (ValueError, AttributeError):
        return False


def validate_new_account(username: str, password: str, confirm: str):
    """Return an error message, or None if the input is valid."""
    if not USERNAME_RE.match(username):
        return "Username must be 3–30 characters: letters, numbers, dot, dash or underscore."
    if len(password) < MIN_PASSWORD:
        return f"Password must be at least {MIN_PASSWORD} characters."
    if password != confirm:
        return "Passwords do not match."
    return None


def login(db, username: str, password: str):
    """Return (ok, message)."""
    doc = db.collection("accounts").document(username).get()
    if not doc.exists:
        return False, "Account not found. Used this app before? Sign up with the same username to secure your list."
    if not verify_password(password, doc.to_dict().get("password_hash", "")):
        return False, "Incorrect username or password."
    return True, ""


def signup(db, username: str, password: str):
    """Create the account. Existing lists from before passwords were added are kept. Return (ok, message)."""
    ref = db.collection("accounts").document(username)
    if ref.get().exists:
        return False, "That username is already taken."
    ref.set({"password_hash": hash_password(password), "created_at": datetime.now(timezone.utc).isoformat()})
    return True, ""
