"""Accounts: sign up with email OTP, login, blocking, and forgot-password by email link.

Secrets needed in Streamlit (Settings > Secrets):
  DB_URL, ADMIN_PHONE, SMTP_USER (your Gmail address), SMTP_PASSWORD (16-letter Google app password)
Optional secret:
  APP_URL  (the web address of your app, used inside the reset email;
            if you leave it out, the address in APP_URL_DEFAULT below is used)
"""
import hashlib
import hmac
import re
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from urllib.parse import quote_plus, urlsplit, urlunsplit

import bcrypt
import streamlit as st
from sqlalchemy import create_engine, text

# ---------- settings you can change ----------
OTP_MINUTES = 10                    # how long a code works
VERIFIED_MINUTES = 15               # after the code is right, time allowed to finish sign up
RESEND_SECONDS = 60                 # wait between two codes for the same email
MAX_SENDS_PER_EMAIL_PER_HOUR = 5    # codes per email per hour
MAX_SENDS_TOTAL_PER_HOUR = 60       # codes for everybody per hour (protects Gmail's daily limit)
MAX_WRONG_TRIES = 5                 # wrong guesses before the code is locked

# --- forgot password ---
RESET_MINUTES = 30                  # how long a reset link works
MAX_RESETS_PER_EMAIL_PER_HOUR = 3   # reset links per email per hour
APP_URL_DEFAULT = "https://math-practice-master.streamlit.app"
MIN_PASSWORD_LEN = 6

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------- database ----------
def _normalized_db_url() -> str:
    raw = str(st.secrets["DB_URL"]).strip()
    if raw.startswith("postgres://"):
        raw = "postgresql://" + raw[len("postgres://"):]
    return raw


@st.cache_resource
def engine():
    return create_engine(_normalized_db_url(), pool_pre_ping=True)


@st.cache_resource
def init_db():
    """Creates the tables the first time. Safe to run again and again."""
    with engine().begin() as c:
        c.execute(text("""
            CREATE TABLE IF NOT EXISTS users (
                phone TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                is_blocked INTEGER DEFAULT 0,
                email TEXT
            )"""))
        c.execute(text("""
            CREATE TABLE IF NOT EXISTS email_otps (
                email TEXT PRIMARY KEY,
                code_hash TEXT NOT NULL,
                expires_at TIMESTAMPTZ NOT NULL,
                attempts INTEGER DEFAULT 0,
                verified BOOLEAN DEFAULT FALSE,
                last_sent TIMESTAMPTZ NOT NULL,
                window_start TIMESTAMPTZ NOT NULL,
                sent_count INTEGER DEFAULT 1
            )"""))
        c.execute(text("""
            CREATE TABLE IF NOT EXISTS password_resets (
                token_hash TEXT PRIMARY KEY,
                phone TEXT NOT NULL,
                email TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL,
                expires_at TIMESTAMPTZ NOT NULL,
                used BOOLEAN DEFAULT FALSE
            )"""))
    # For tables made before email existed: add the column (each step on its own).
    for sql in ("ALTER TABLE users ADD COLUMN IF NOT EXISTS email TEXT",
                "CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique ON users (lower(email))"):
        try:
            with engine().begin() as c:
                c.execute(text(sql))
        except Exception as e:      # harmless if it already exists
            print("init_db note:", e)
    return True


def _now():
    return datetime.now(timezone.utc)


def _aware(dt):
    """Makes any date read from the database timezone-aware."""
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def clean_email(email):
    return (email or "").strip().lower()


# ---------- email OTP ----------
def _code_hash(email, code):
    key = st.secrets["SMTP_PASSWORD"].encode()
    return hmac.new(key, f"{email}:{code}".encode(), hashlib.sha256).hexdigest()


def _send_email(to_email, code):
    user = st.secrets["SMTP_USER"]
    password = st.secrets["SMTP_PASSWORD"].replace(" ", "")
    msg = EmailMessage()
    msg["Subject"] = "Your Math Practice Master verification code"
    msg["From"] = f"Math Practice Master <{user}>"
    msg["To"] = to_email
    msg.set_content(
        f"Your verification code is: {code}\n\n"
        f"It works for {OTP_MINUTES} minutes. "
        f"If you did not ask for this code, please ignore this email."
    )
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
        server.starttls(context=ssl.create_default_context())
        server.login(user, password)
        server.send_message(msg)


def check_signup_details(name, phone, email, password):
    """Checks the form before any code is sent. Returns an error text, or None if all is fine."""
    phone, email = (phone or "").strip(), clean_email(email)
    if not (name or "").strip():
        return "Please enter your name."
    if not phone.isdigit() or len(phone) != 10:
        return "Enter a valid 10-digit phone number."
    if not EMAIL_RE.match(email):
        return "Enter a valid email address."
    if len(password or "") < 6:
        return "Password must be at least 6 characters."
    with engine().connect() as c:
        if c.execute(text("SELECT 1 FROM users WHERE phone=:p"), {"p": phone}).fetchone():
            return "This phone number is already registered."
        if c.execute(text("SELECT 1 FROM users WHERE lower(email)=:e"), {"e": email}).fetchone():
            return "This email is already registered."
    return None


def send_otp(email):
    """Emails a new 6-digit code. Returns an error text, or None if it was sent."""
    email = clean_email(email)
    if not EMAIL_RE.match(email):
        return "Enter a valid email address."
    now = _now()
    with engine().connect() as c:
        row = c.execute(
            text("SELECT last_sent, window_start, sent_count FROM email_otps WHERE email=:e"),
            {"e": email}).fetchone()
        total = c.execute(
            text("SELECT COUNT(*) FROM email_otps WHERE last_sent > :t"),
            {"t": now - timedelta(hours=1)}).scalar()
    if total >= MAX_SENDS_TOTAL_PER_HOUR:
        return "Too many codes are being requested right now. Please try again a little later."

    window_start, sent_count = now, 1
    if row:
        wait = RESEND_SECONDS - (now - _aware(row.last_sent)).total_seconds()
        if wait > 0:
            return f"Please wait {int(wait) + 1} seconds before asking for a new code."
        ws = _aware(row.window_start)
        if now - ws < timedelta(hours=1):
            if row.sent_count >= MAX_SENDS_PER_EMAIL_PER_HOUR:
                return "Too many codes were requested for this email. Please try again in an hour."
            window_start, sent_count = ws, row.sent_count + 1

    code = f"{secrets.randbelow(10 ** 6):06d}"
    try:
        _send_email(email, code)
    except Exception as e:
        print("send email failed:", repr(e))        # shows in 'Manage app' logs
        return "Could not send the email. Please check the address and try again."

    with engine().begin() as c:
        c.execute(text("""
            INSERT INTO email_otps (email, code_hash, expires_at, attempts, verified,
                                    last_sent, window_start, sent_count)
            VALUES (:e, :h, :x, 0, :v, :n, :w, :c)
            ON CONFLICT (email) DO UPDATE SET
                code_hash=:h, expires_at=:x, attempts=0, verified=:v,
                last_sent=:n, window_start=:w, sent_count=:c"""),
            {"e": email, "h": _code_hash(email, code), "x": now + timedelta(minutes=OTP_MINUTES),
             "v": False, "n": now, "w": window_start, "c": sent_count})
    return None


def verify_otp(email, code):
    """Checks the code the student typed. Returns an error text, or None if it is right."""
    email, code = clean_email(email), (code or "").strip()
    if not (code.isdigit() and len(code) == 6):
        return "Enter the 6-digit code."
    now = _now()
    with engine().begin() as c:
        row = c.execute(
            text("SELECT code_hash, expires_at, attempts FROM email_otps WHERE email=:e"),
            {"e": email}).fetchone()
        if not row or _aware(row.expires_at) < now:
            return "This code has expired. Please ask for a new one."
        if row.attempts >= MAX_WRONG_TRIES:
            return "Too many wrong tries. Please ask for a new code."
        if not hmac.compare_digest(row.code_hash, _code_hash(email, code)):
            c.execute(text("UPDATE email_otps SET attempts = attempts + 1 WHERE email=:e"),
                      {"e": email})
            left = MAX_WRONG_TRIES - row.attempts - 1
            return (f"Wrong code. You have {left} {'try' if left == 1 else 'tries'} left."
                    if left > 0 else "Too many wrong tries. Please ask for a new code.")
        c.execute(text("UPDATE email_otps SET verified=:v, expires_at=:x WHERE email=:e"),
                  {"v": True, "x": now + timedelta(minutes=VERIFIED_MINUTES), "e": email})
    return None


# ---------- accounts ----------
def register(name, phone, email, password):
    """Creates the account, but only if this email has just been verified."""
    err = check_signup_details(name, phone, email, password)
    if err:
        return err
    phone, email, name = phone.strip(), clean_email(email), name.strip()
    h = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        with engine().begin() as c:
            row = c.execute(
                text("SELECT verified, expires_at FROM email_otps WHERE email=:e"),
                {"e": email}).fetchone()
            if not row or not row.verified or _aware(row.expires_at) < _now():
                return "Please verify your email with the code first."
            c.execute(text("INSERT INTO users (phone,name,email,password_hash) "
                           "VALUES (:p,:n,:e,:h)"),
                      {"p": phone, "n": name, "e": email, "h": h})
            c.execute(text("DELETE FROM email_otps WHERE email=:e"), {"e": email})
        return None
    except Exception as e:
        print("register failed:", repr(e))
        return "Could not create the account. This phone number or email may already be registered."


def find_user_by_email(email):
    """Finds an account by email (used for 'Continue with Google')."""
    with engine().connect() as c:
        return c.execute(
            text("SELECT phone,name,is_blocked FROM users WHERE lower(email)=:e"),
            {"e": clean_email(email)}).fetchone()


def create_google_user(name, phone, email):
    """Makes an account for someone whose email Google has already confirmed.
    They have no password (they always use the Google button)."""
    name, phone, email = (name or "").strip(), (phone or "").strip(), clean_email(email)
    if not name:
        return "Please enter your name."
    if not phone.isdigit() or len(phone) != 10:
        return "Enter a valid 10-digit phone number."
    if not EMAIL_RE.match(email):
        return "Google did not give a valid email address."
    unusable = bcrypt.hashpw(secrets.token_urlsafe(32).encode(), bcrypt.gensalt()).decode()
    try:
        with engine().begin() as c:
            if c.execute(text("SELECT 1 FROM users WHERE phone=:p"), {"p": phone}).fetchone():
                return "This phone number is already registered."
            if c.execute(text("SELECT 1 FROM users WHERE lower(email)=:e"), {"e": email}).fetchone():
                return "This email is already registered."
            c.execute(text("INSERT INTO users (phone,name,email,password_hash) "
                           "VALUES (:p,:n,:e,:h)"),
                      {"p": phone, "n": name, "e": email, "h": unusable})
        return None
    except Exception as e:
        print("create_google_user failed:", repr(e))
        return "Could not create the account. This email may already be registered."


def login(identifier, password):
    """Log in with the email address (the phone number is kept on the account but is not used to log in)."""
    ident = clean_email(identifier)
    if not EMAIL_RE.match(ident):
        return None, "Please log in with your email address."
    with engine().connect() as c:
        row = c.execute(text("SELECT phone,name,password_hash,is_blocked FROM users "
                             "WHERE lower(email)=:e"), {"e": ident}).fetchone()
    if not row or not bcrypt.checkpw((password or "").encode(), row.password_hash.encode()):
        return None, "Wrong email address or password."
    if row.is_blocked:
        return None, "Your account has been blocked. Contact the admin."
    return {"phone": row.phone, "name": row.name}, None


def login_admin(phone, password, expected_admin_phone=""):
    """Log in an admin using their phone number and password."""
    clean_phone = (phone or "").strip()
    expected = (expected_admin_phone or "").strip()

    if not clean_phone.isdigit() or len(clean_phone) != 10:
        return None, "Enter a valid 10-digit admin phone number."
    if expected and clean_phone != expected:
        return None, "Invalid admin phone number."

    with engine().connect() as c:
        row = c.execute(
            text("SELECT phone, name, password_hash, is_blocked FROM users WHERE phone = :p"),
            {"p": clean_phone},
        ).fetchone()

    if not row or not bcrypt.checkpw((password or "").encode(), row.password_hash.encode()):
        return None, "Wrong admin phone number or password."
    if row.is_blocked:
        return None, "This admin account is blocked."
    return {"phone": row.phone, "name": row.name}, None


def delete_and_reset_admin(old_phone, new_phone, new_name, new_password):
    """Deletes the old admin phone/credentials and creates a fresh admin account."""
    old_p = (old_phone or "").strip()
    new_p = (new_phone or "").strip()
    clean_name = (new_name or "Admin").strip()

    if not new_p.isdigit() or len(new_p) != 10:
        return False, "New admin phone must be a valid 10-digit number."
    if len(new_password or "") < MIN_PASSWORD_LEN:
        return False, f"New password must be at least {MIN_PASSWORD_LEN} characters."

    pw_hash = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
    try:
        with engine().begin() as c:
            if old_p:
                c.execute(text("DELETE FROM password_resets WHERE phone = :p"), {"p": old_p})
                c.execute(text("DELETE FROM users WHERE phone = :p"), {"p": old_p})
            c.execute(text("DELETE FROM password_resets WHERE phone = :p"), {"p": new_p})
            c.execute(text("DELETE FROM users WHERE phone = :p"), {"p": new_p})
            c.execute(
                text(
                    "INSERT INTO users (phone, name, email, password_hash, is_blocked)
