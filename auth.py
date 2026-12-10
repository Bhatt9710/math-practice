from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st


# ---------------------------------------------------------------------------
# Configuration & Database Connection
# ---------------------------------------------------------------------------

def get_db_url() -> str:"postgresql+psycopg2://postgres.aginstwusvwlebhmwugs:lsyLJEfg297rsgVH@aws-1-ap-south-1.pooler.supabase.com:5432/postgres"
    """Retrieve DB_URL from Streamlit secrets or environment variables."""
    try:
        if hasattr(st, "secrets") and "DB_URL" in st.secrets and st.secrets["DB_URL"]:
            return str(st.secrets["DB_URL"]).strip()
    except Exception:
        pass

    env_url = os.environ.get("DB_URL", "postgresql+psycopg2://postgres.aginstwusvwlebhmwugs:lsyLJEfg297rsgVH@aws-1-ap-south-1.pooler.supabase.com:5432/postgres").strip()
    if env_url:
        return env_url

    raise RuntimeError("DB_URL is not configured in Streamlit Secrets or environment variables.")


def get_admin_phone_secret() -> str:
    """Return configured ADMIN_PHONE from secrets/env if present."""
    try:
        if hasattr(st, "secrets") and "ADMIN_PHONE" in st.secrets:
            return normalize_phone(str(st.secrets["ADMIN_PHONE"]))
    except Exception:
        pass
    return normalize_phone(os.environ.get("ADMIN_PHONE", ""))


def get_connection():
    """Create a new PostgreSQL database connection."""
    return psycopg2.connect(get_db_url())


# ---------------------------------------------------------------------------
# Formatting & Password Hashing Helpers
# ---------------------------------------------------------------------------

def normalize_phone(phone: str | None) -> str:
    """Extract digits and return a 10-digit phone string when possible."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits


def is_valid_10_digit_phone(phone: str | None) -> bool:
    return bool(re.fullmatch(r"\d{10}", normalize_phone(phone)))


def normalize_email(email: str | None) -> str:
    return (email or "").strip().lower()


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt."""
    if not password:
        raise ValueError("Password cannot be empty.")
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200_000,
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    """Verify a plaintext password against a 'salt$digest' hash."""
    if not password or not stored_hash or "$" not in stored_hash:
        return False
    salt, expected_digest = stored_hash.split("$", 1)
    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200_000,
    ).hex()
    return hmac.compare_digest(actual_digest, expected_digest)


# ---------------------------------------------------------------------------
# Schema Initialization
# ---------------------------------------------------------------------------

def init_db() -> None:
    """Create required tables and indexes if they do not exist."""
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(120) NOT NULL,
                        email VARCHAR(255) UNIQUE,
                        phone VARCHAR(20) UNIQUE,
                        role VARCHAR(20) NOT NULL DEFAULT 'user',
                        auth_provider VARCHAR(30) NOT NULL DEFAULT 'local',
                        password_hash TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )
                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
                    """
                )
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# User Registration & Authentication (Root / Standard & Google)
# ---------------------------------------------------------------------------

def register_user(
    name: str,
    email: str | None = None,
    phone: str | None = None,
    password: str | None = None,
    auth_provider: str = "local",
) -> tuple[bool, str]:
    """
    Register a standard/Google user.
    Because deleted accounts are hard-deleted, re-registering with a previously
    used email or phone works cleanly.
    """
    clean_name = (name or "").strip()
    clean_email = normalize_email(email) or None
    clean_phone = normalize_phone(phone) or None

    if not clean_name:
        return False, "Please enter your name."
    if not clean_email and not clean_phone:
        return False, "Please provide an email address or phone number."
    if clean_phone and not is_valid_10_digit_phone(clean_phone):
        return False, "Phone number must be 10 digits."
    if auth_provider == "local" and (not password or len(password) < 6):
        return False, "Password must be at least 6 characters."

    pw_hash = hash_password(password) if password else None

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                if clean_email:
                    cur.execute("SELECT id FROM users WHERE lower(email) = %s", (clean_email,))
                    if cur.fetchone():
                        return False, "An account with this email already exists."

                if clean_phone:
                    cur.execute("SELECT id FROM users WHERE phone = %s", (clean_phone,))
                    if cur.fetchone():
                        return False, "An account with this phone number already exists."

                cur.execute(
                    """
                    INSERT INTO users (name, email, phone, role, auth_provider, password_hash)
                    VALUES (%s, %s, %s, 'user', %s, %s)
                    RETURNING id;
                    """,
                    (clean_name, clean_email, clean_phone, auth_provider, pw_hash),
                )
                user_id = cur.fetchone()[0]
        return True, f"Account created successfully (ID: {user_id})."
    except Exception as exc:
        return False, f"Registration failed: {exc}"
    finally:
        conn.close()


def login_user(identifier: str, password: str | None = None, google_user: dict[str, Any] | None = None) -> tuple[bool, str, dict[str, Any] | None]:
    """
    Authenticate a regular (non-admin) user via email/phone + password or Google profile.
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            if google_user:
                g_email = normalize_email(google_user.get("email"))
                g_name = (google_user.get("name") or g_email.split("@")[0] or "User").strip()
                if not g_email:
                    return False, "Google account did not provide an email.", None

                cur.execute(
                    "SELECT id, name, email, phone, role, auth_provider FROM users WHERE lower(email) = %s",
                    (g_email,),
                )
                row = cur.fetchone()
                if row:
                    if (row["role"] or "").lower() == "admin":
                        return False, "Please use the admin login page (?admin=1) for admin accounts.", None
                    return True, "Logged in with Google.", dict(row)

                with conn:
                    cur.execute(
                        """
                        INSERT INTO users (name, email, role, auth_provider)
                        VALUES (%s, %s, 'user', 'google')
                        RETURNING id, name, email, phone, role, auth_provider;
                        """,
                        (g_name, g_email),
                    )
                    created = dict(cur.fetchone())
                return True, "Account created and logged in with Google.", created

            clean_id = (identifier or "").strip()
            clean_email = normalize_email(clean_id)
            clean_phone = normalize_phone(clean_id)

            cur.execute(
                """
                SELECT id, name, email, phone, role, auth_provider, password_hash
                FROM users
                WHERE lower(email) = %s OR phone = %s
                LIMIT 1;
                """,
                (clean_email, clean_phone),
            )
            row = cur.fetchone()
            if not row:
                return False, "No account found with those credentials.", None

            if (row["role"] or "").lower() == "admin":
                return False, "Admin accounts must log in at /?admin=1.", None

            if not verify_password(password or "", row["password_hash"]):
                return False, "Invalid password.", None

            user_data = {k: v for k, v in row.items() if k != "password_hash"}
            return True, "Login successful.", user_data
    except Exception as exc:
        return False, f"Login error: {exc}", None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Admin Authentication & Credential Reset (/?admin=1)
# ---------------------------------------------------------------------------

def authenticate_admin(phone: str, password: str) -> tuple[bool, str, dict[str, Any] | None]:
    """Authenticate an admin user using a 10-digit phone number and password."""
    clean_phone = normalize_phone(phone)
    if not is_valid_10_digit_phone(clean_phone):
        return False, "Please enter a valid 10-digit admin phone number.", None

    configured_phone = get_admin_phone_secret()
    if configured_phone and clean_phone != configured_phone:
        return False, "This phone number does not match the configured ADMIN_PHONE.", None

    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, name, email, phone, role, password_hash
                FROM users
                WHERE phone = %s AND lower(role) = 'admin'
                LIMIT 1;
                """,
                (clean_phone,),
            )
            row = cur.fetchone()
            if not row:
                return False, "Admin account not found for this phone number.", None

            if not verify_password(password or "", row["password_hash"]):
                return False, "Invalid admin password.", None

            admin_data = {k: v for k, v in row.items() if k != "password_hash"}
            return True, "Admin authenticated.", admin_data
    except Exception as exc:
        return False, f"Admin login failed: {exc}", None
    finally:
        conn.close()


def delete_and_reset_admin(
    old_phone: str,
    new_phone: str,
    new_name: str,
    new_password: str,
) -> tuple[bool, str]:
    """Delete an existing admin account (optional) and create/reset the new admin account."""
    clean_old = normalize_phone(old_phone)
    clean_new = normalize_phone(new_phone)
    clean_name = (new_name or "Admin").strip() or "Admin"

    if clean_old and not is_valid_10_digit_phone(clean_old):
        return False, "Old admin phone must be 10 digits or left blank."
    if not is_valid_10_digit_phone(clean_new):
        return False, "New admin phone must be a valid 10-digit number."
    if not new_password or len(new_password) < 6:
        return False, "New admin password must be at least 6 characters."

    pw_hash = hash_password(new_password)

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                if clean_old and clean_old != clean_new:
                    cur.execute(
                        "DELETE FROM users WHERE phone = %s AND lower(role) = 'admin';",
                        (clean_old,),
                    )

                cur.execute("SELECT id FROM users WHERE phone = %s;", (clean_new,))
                existing = cur.fetchone()

                if existing:
                    cur.execute(
                        """
                        UPDATE users
                        SET name = %s, role = 'admin', auth_provider = 'local', password_hash = %s
                        WHERE phone = %s;
                        """,
                        (clean_name, pw_hash, clean_new),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO users (name, phone, role, auth_provider, password_hash)
                        VALUES (%s, %s, 'admin', 'local', %s);
                        """,
                        (clean_name, clean_new, pw_hash),
                    )
        return True, f"Admin account reset for phone {clean_new}."
    except Exception as exc:
        return False, f"Failed to reset admin account: {exc}"
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Admin User Management: List & Delete User for Clean Re-Registration
# ---------------------------------------------------------------------------

def list_non_admin_users(search: str = "") -> list[dict[str, Any]]:
    """Return non-admin user accounts so the admin can review and manage them."""
    term = f"%{(search or '').strip()}%"
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            if (search or "").strip():
                cur.execute(
                    """
                    SELECT id, name, email, phone, auth_provider, created_at
                    FROM users
                    WHERE lower(role) <> 'admin'
                      AND (
                          name ILIKE %s
                          OR COALESCE(email, '') ILIKE %s
                          OR COALESCE(phone, '') ILIKE %s
                      )
                    ORDER BY id DESC;
                    """,
                    (term, term, term),
                )
            else:
                cur.execute(
                    """
                    SELECT id, name, email, phone, auth_provider, created_at
                    FROM users
                    WHERE lower(role) <> 'admin'
                    ORDER BY id DESC;
                    """
                )
            return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def delete_user_for_reregistration(user_identifier: str | int) -> tuple[bool, str]:
    """
    Permanently delete a non-admin user account (by user ID, email, or 10-digit phone)
    and any dependent records so that the user can register again later with the
    exact same credentials.
    """
    raw = str(user_identifier or "").strip()
    if not raw:
        return False, "Please provide a user ID, email, or phone number."

    clean_email = normalize_email(raw)
    clean_phone = normalize_phone(raw)
    user_id_param: int | None = int(raw) if raw.isdigit() and len(raw) < 10 else None

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, name, email, phone, role
                    FROM users
                    WHERE (%s IS NOT NULL AND id = %s)
                       OR lower(COALESCE(email, '')) = %s
                       OR (%s <> '' AND COALESCE(phone, '') = %s)
                    LIMIT 1;
                    """,
                    (user_id_param, user_id_param, clean_email, clean_phone, clean_phone),
                )
                row = cur.fetchone()
                if not row:
                    return False, f"No user account found matching '{raw}'."

                target_id, target_name, target_email, target_phone, target_role = row
                if (target_role or "").lower() == "admin":
                    return False, "Admin accounts cannot be deleted through user account deletion."

                # Delete dependent/child records first if your schema has extra tables
                # referencing users(id), e.g.:
                # cur.execute("DELETE FROM sessions WHERE user_id = %s;", (target_id,))
                # cur.execute("DELETE FROM user_progress WHERE user_id = %s;", (target_id,))

                # Hard-delete the user record so email/phone/credentials can be reused
                cur.execute("DELETE FROM users WHERE id = %s;", (target_id,))

        label = target_email or target_phone or target_name or f"ID {target_id}"
        return True, f"Deleted account '{label}'. The user can now register again with the same credentials."
    except Exception as exc:
        return False, f"Failed to delete user account: {exc}"
    finally:
        conn.close()
