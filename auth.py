import bcrypt
import streamlit as st
from sqlalchemy import create_engine, text


@st.cache_resource
def engine():
    return create_engine(st.secrets["DB_URL"], pool_pre_ping=True)


def init_db():
    with engine().begin() as c:
        c.execute(text("""
            CREATE TABLE IF NOT EXISTS users (
                phone TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                is_blocked INTEGER DEFAULT 0
            )"""))


def register(name, phone, password):
    if not name.strip() or not phone.isdigit() or len(phone) != 10:
        return "Enter a valid name and 10-digit phone number."
    if len(password) < 6:
        return "Password must be at least 6 characters."
    h = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        with engine().begin() as c:
            c.execute(
                text("INSERT INTO users (phone,name,password_hash) VALUES (:p,:n,:h)"),
                {"p": phone, "n": name.strip(), "h": h},
            )
        return None
    except Exception:
        return "This phone number is already registered."


def login(phone, password):
    with engine().connect() as c:
        row = c.execute(
            text("SELECT name,password_hash,is_blocked FROM users WHERE phone=:p"),
            {"p": phone},
        ).fetchone()
    if not row or not bcrypt.checkpw(password.encode(), row.password_hash.encode()):
        return None, "Wrong phone number or password."
    if row.is_blocked:
        return None, "Your account has been blocked. Contact the admin."
    return {"phone": phone, "name": row.name}, None


def is_blocked(phone):
    with engine().connect() as c:
        r = c.execute(
            text("SELECT is_blocked FROM users WHERE phone=:p"), {"p": phone}
        ).fetchone()
    return (r is None) or bool(r.is_blocked)


def list_users():
    with engine().connect() as c:
        return c.execute(
            text("SELECT phone,name,is_blocked FROM users ORDER BY name")
        ).fetchall()


def set_blocked(phone, value):
    with engine().begin() as c:
        c.execute(
            text("UPDATE users SET is_blocked=:v WHERE phone=:p"),
            {"v": int(value), "p": phone},
        )


def reset_password(phone, new_password):
    h = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
    with engine().begin() as c:
        c.execute(
            text("UPDATE users SET password_hash=:h WHERE phone=:p"),
            {"h": h, "p": phone},
        )
