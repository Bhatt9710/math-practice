"""Accounts: sign up with email OTP, login, blocking, and forgot-password by email link.

Secrets needed in Streamlit (Settings > Secrets):
  DB_URL, ADMIN_PHONE, SMTP_USER (your Gmail address), SMTP_PASSWORD (16-letter Google app password)
Optional secret:
  APP_URL  (the web address of your app, used inside the reset email;
            if you leave it out, the address in APP_URL_DEFAULT below is used)
Secret for the private admin door:
  ADMIN_LINK_KEY  (a long random text, 8+ characters. The admin login page opens only at
                   https://your-app/?admin=THAT-TEXT . Students never see any admin option.)
"""
import hashlib
import hmac
import re
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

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

# --- private admin door ---
ADMIN_MAX_FAILS = 5                 # wrong admin passwords before the door locks
ADMIN_LOCK_MINUTES = 15             # how long it stays locked

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------- database ----------
@st.cache_resource
def engine():
    return create_engine(st.secrets["DB_URL"], pool_pre_ping=True)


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
        c.execute(text("""
            CREATE TABLE IF NOT EXISTS admin_login_guard (
                k TEXT PRIMARY KEY,
                fails INTEGER DEFAULT 0,
                locked_until TIMESTAMPTZ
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
    if is_admin_account(phone):
        return "This phone number is already registered."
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
    if is_admin_account(phone):
        return "This phone number is already registered."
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
    if row is not None and admin_door_is_set_up() and is_admin_account(row.phone):
        row = None            # the admin never logs in here: same message as a wrong password
    if not row or not bcrypt.checkpw((password or "").encode(), row.password_hash.encode()):
        return None, "Wrong email address or password."
    if row.is_blocked:
        return None, "Your account has been blocked. Contact the admin."
    return {"phone": row.phone, "name": row.name}, None


def is_blocked(phone):
    with engine().connect() as c:
        r = c.execute(text("SELECT is_blocked FROM users WHERE phone=:p"), {"p": phone}).fetchone()
    return (r is None) or bool(r.is_blocked)


def list_users():
    with engine().connect() as c:
        return c.execute(
            text("SELECT phone,name,email,is_blocked FROM users ORDER BY name")).fetchall()


def set_blocked(phone, value):
    with engine().begin() as c:
        c.execute(text("UPDATE users SET is_blocked=:v WHERE phone=:p"),
                  {"v": int(value), "p": phone})


def reset_password(phone, new_password):
    h = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
    with engine().begin() as c:
        c.execute(text("UPDATE users SET password_hash=:h WHERE phone=:p"), {"h": h, "p": phone})


# ---------- the private admin door ----------
def admin_phone():
    return str(st.secrets.get("ADMIN_PHONE", "")).strip()


def _admin_link_key():
    return str(st.secrets.get("ADMIN_LINK_KEY", "")).strip()


def admin_door_is_set_up():
    """The door exists only when ADMIN_PHONE and a long enough ADMIN_LINK_KEY are in Secrets."""
    return bool(admin_phone()) and len(_admin_link_key()) >= 8


def is_admin_link(value):
    """True only for the exact secret text from the private link (compared safely)."""
    if not admin_door_is_set_up() or not value:
        return False
    return hmac.compare_digest(str(value).encode(), _admin_link_key().encode())


def is_admin_account(phone):
    ap = admin_phone()
    return bool(ap) and str(phone or "").strip() == ap


def admin_account_exists():
    with engine().connect() as c:
        return c.execute(text("SELECT 1 FROM users WHERE phone=:p"),
                         {"p": admin_phone()}).fetchone() is not None


def create_admin_account(name, email, password):
    """One-time set-up of the admin account (only reachable from the private link)."""
    email = clean_email(email)
    if not admin_door_is_set_up():
        return "Admin login is not set up."
    if not (name or "").strip():
        return "Please enter your name."
    if not EMAIL_RE.match(email):
        return "Enter a valid email address."
    if len(password or "") < MIN_PASSWORD_LEN:
        return f"Password must be at least {MIN_PASSWORD_LEN} characters."
    h = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        with engine().begin() as c:
            if c.execute(text("SELECT 1 FROM users WHERE phone=:p"),
                         {"p": admin_phone()}).fetchone():
                return "The admin account already exists."
            if c.execute(text("SELECT 1 FROM users WHERE lower(email)=:e"), {"e": email}).fetchone():
                return "This email is already registered."
            c.execute(text("INSERT INTO users (phone,name,email,password_hash) "
                           "VALUES (:p,:n,:e,:h)"),
                      {"p": admin_phone(), "n": name.strip(), "e": email, "h": h})
        return None
    except Exception as e:
        print("create_admin_account failed:", repr(e))
        return "Could not create the admin account."


def _admin_minutes_locked():
    """0 if the door is open, otherwise the minutes left until it opens again."""
    with engine().connect() as c:
        row = c.execute(text("SELECT locked_until FROM admin_login_guard WHERE k='admin'")).fetchone()
    if row is not None and row.locked_until is not None:
        left = (_aware(row.locked_until) - _now()).total_seconds()
        if left > 0:
            return int(left // 60) + 1
    return 0


def _admin_set_guard(fails, locked_until):
    with engine().begin() as c:
        c.execute(text("INSERT INTO admin_login_guard (k, fails, locked_until) "
                       "VALUES ('admin', :f, :l) "
                       "ON CONFLICT (k) DO UPDATE SET fails=:f, locked_until=:l"),
                  {"f": fails, "l": locked_until})


def _admin_note_failure():
    with engine().connect() as c:
        row = c.execute(text("SELECT fails FROM admin_login_guard WHERE k='admin'")).fetchone()
    fails = (row.fails if row is not None and row.fails else 0) + 1
    if fails >= ADMIN_MAX_FAILS:
        _admin_set_guard(0, _now() + timedelta(minutes=ADMIN_LOCK_MINUTES))
    else:
        _admin_set_guard(fails, None)


def admin_login(phone, password):
    """Admin login with phone number + password. Returns ({'phone','name'}, None) or (None, error).
    After ADMIN_MAX_FAILS wrong tries the door locks for ADMIN_LOCK_MINUTES."""
    if not admin_door_is_set_up():
        return None, "Admin login is not set up."
    minutes = _admin_minutes_locked()
    if minutes:
        return None, f"Too many wrong tries. Please try again in about {minutes} minute(s)."
    with engine().connect() as c:
        row = c.execute(text("SELECT phone,name,password_hash,is_blocked FROM users WHERE phone=:p"),
                        {"p": admin_phone()}).fetchone()
    right_phone = hmac.compare_digest((phone or "").strip().encode(), admin_phone().encode())
    right_pass = row is not None and bcrypt.checkpw((password or "").encode(),
                                                    row.password_hash.encode())
    if not (right_phone and right_pass):
        _admin_note_failure()
        return None, "Wrong phone number or password."
    if row.is_blocked:
        return None, "This account is blocked."
    _admin_set_guard(0, None)
    return {"phone": row.phone, "name": row.name}, None


# ---------- forgot password (link by email) ----------
def _token_hash(token):
    """Only this scrambled form is stored, so a leaked database cannot be used to reset anyone."""
    key = st.secrets["SMTP_PASSWORD"].encode()
    return hmac.new(key, f"reset:{token}".encode(), hashlib.sha256).hexdigest()


def _app_url():
    try:
        url = st.secrets["APP_URL"]
    except Exception:
        url = APP_URL_DEFAULT
    return str(url).rstrip("/")


def _send_reset_email(to_email, name, link):
    user = st.secrets["SMTP_USER"]
    password = st.secrets["SMTP_PASSWORD"].replace(" ", "")
    msg = EmailMessage()
    msg["Subject"] = "Reset your Math Practice Master password"
    msg["From"] = f"Math Practice Master <{user}>"
    msg["To"] = to_email
    msg.set_content(
        f"Hello {name},\n\n"
        f"We received a request to reset the password of your Math Practice Master account.\n"
        f"Click this link to choose a new password:\n\n{link}\n\n"
        f"The link works once and for {RESET_MINUTES} minutes.\n"
        f"If you did not ask for this, please ignore this email. Your password will not change."
    )
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
        server.starttls(context=ssl.create_default_context())
        server.login(user, password)
        server.send_message(msg)


def send_reset_link(email):
    """Emails a one-time reset link if this email belongs to an account.

    It never says whether the email is registered, so nobody can use it to find out who has
    an account. Problems are written to the 'Manage app' logs instead.
    """
    email = clean_email(email)
    if not EMAIL_RE.match(email):
        return
    now = _now()
    try:
        with engine().connect() as c:
            user = c.execute(text("SELECT phone,name,is_blocked FROM users WHERE lower(email)=:e"),
                             {"e": email}).fetchone()
            if user is None or user.is_blocked:
                return
            recent = c.execute(
                text("SELECT COUNT(*) FROM password_resets WHERE email=:e AND created_at > :t"),
                {"e": email, "t": now - timedelta(hours=1)}).scalar()
            total = c.execute(
                text("SELECT COUNT(*) FROM password_resets WHERE created_at > :t"),
                {"t": now - timedelta(hours=1)}).scalar()
        if recent >= MAX_RESETS_PER_EMAIL_PER_HOUR or total >= MAX_SENDS_TOTAL_PER_HOUR:
            print("reset link skipped: rate limit for", email)
            return

        token = secrets.token_urlsafe(32)
        with engine().begin() as c:
            c.execute(text("DELETE FROM password_resets WHERE expires_at < :t"),
                      {"t": now - timedelta(days=1)})        # tidy up old rows
            c.execute(text("INSERT INTO password_resets "
                           "(token_hash, phone, email, created_at, expires_at, used) "
                           "VALUES (:h, :p, :e, :n, :x, :u)"),
                      {"h": _token_hash(token), "p": user.phone, "e": email, "n": now,
                       "x": now + timedelta(minutes=RESET_MINUTES), "u": False})
        _send_reset_email(email, user.name, f"{_app_url()}/?reset={token}")
    except Exception as e:
        print("send_reset_link failed:", repr(e))


def check_reset_token(token):
    """Returns the account (phone, name, is_blocked) if the link is valid, otherwise None.
    Only looks; it does not use up the link."""
    token = (token or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_\-]{20,80}", token):
        return None
    try:
        with engine().connect() as c:
            return c.execute(text("""
                SELECT u.phone, u.name, u.is_blocked
                FROM password_resets r JOIN users u ON u.phone = r.phone
                WHERE r.token_hash = :h AND r.used = FALSE AND r.expires_at > :n"""),
                {"h": _token_hash(token), "n": _now()}).fetchone()
    except Exception as e:
        print("check_reset_token failed:", repr(e))
        return None


def complete_reset(token, new_password):
    """Saves the new password and uses up the link.
    Returns ({'phone','name'}, None) on success, or (None, error text)."""
    if len(new_password or "") < MIN_PASSWORD_LEN:
        return None, f"Password must be at least {MIN_PASSWORD_LEN} characters."
    user = check_reset_token(token)
    if user is None:
        return None, "This link is not valid, has expired, or was already used. Please ask for a new one."
    if user.is_blocked:
        return None, "Your account has been blocked. Contact the admin."
    h = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
    try:
        with engine().begin() as c:
            # Marking the link as used and checking it in one step means it can work only once.
            used = c.execute(text("UPDATE password_resets SET used = TRUE "
                                  "WHERE token_hash = :h AND used = FALSE AND expires_at > :n "
                                  "RETURNING phone"),
                             {"h": _token_hash(token.strip()), "n": _now()}).fetchone()
            if used is None:
                return None, "This link was already used. Please ask for a new one."
            c.execute(text("UPDATE users SET password_hash=:h WHERE phone=:p"),
                      {"h": h, "p": user.phone})
            c.execute(text("UPDATE password_resets SET used = TRUE WHERE phone = :p"),
                      {"p": user.phone})                        # old links stop working too
    except Exception as e:
        print("complete_reset failed:", repr(e))
        return None, "Could not save the new password. Please try again."
    return {"phone": user.phone, "name": user.name}, None


def forgot_password_ui():
    """The 'Forgot password?' box. Put it under the Login button."""
    with st.expander("Forgot password?"):
        with st.form("forgot_form"):
            email = st.text_input("Your registered email address", key="forgot_email")
            sent = st.form_submit_button("Send reset link")
        if not sent:
            return
        now = _now()
        last = st.session_state.get("forgot_last_click")
        if last and (now - last).total_seconds() < RESEND_SECONDS:
            wait = int(RESEND_SECONDS - (now - last).total_seconds()) + 1
            st.warning(f"Please wait {wait} seconds before asking again.")
        elif not EMAIL_RE.match(clean_email(email)):
            st.error("Enter a valid email address.")
        else:
            st.session_state["forgot_last_click"] = now
            send_reset_link(email)
            st.success("If this email is registered, we have sent a link to it. "
                       f"Open the email and click the link. It works once, for {RESET_MINUTES} "
                       "minutes. Please check the spam folder too.")


def reset_page_ui(token):
    """The 'Set a new password' screen, shown when the student opens the link from the email.

    Returns {'phone','name'} once the new password is saved, so the app can log the student in
    (do whatever your app does after a successful login). Returns None otherwise.
    """
    st.subheader("Set a new password")
    user = check_reset_token(token)
    if user is None:
        st.error("This link is not valid, has expired, or was already used. "
                 "Please ask for a new one.")
        if st.button("Back to login"):
            st.query_params.clear()
            st.rerun()
        return None
    if user.is_blocked:
        st.error("Your account has been blocked. Contact the admin.")
        return None
    st.write(f"Hello {user.name}! Choose a new password for your account.")
    with st.form("reset_form"):
        pw = st.text_input(f"New password (at least {MIN_PASSWORD_LEN} characters)",
                           type="password", key="reset_pw")
        again = st.text_input("Type the new password again", type="password", key="reset_pw2")
        done = st.form_submit_button("Save password and log in")
    if done:
        if pw != again:
            st.error("The two passwords are not the same.")
            return None
        result, err = complete_reset(token, pw)
        if err:
            st.error(err)
            return None
        st.query_params.clear()
        return result
    return None
