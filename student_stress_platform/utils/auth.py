"""
utils/auth.py
--------------
Authentication and account-management helpers.

Handles:
 - password hashing/verification with bcrypt
 - signup / login / password reset (mock OTP flow)
 - login-history auditing
 - seeding a default admin account on first run
"""

from __future__ import annotations

import datetime as dt
import logging
import random
import re
from typing import Optional

import bcrypt
import streamlit as st
from config import DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD
from database.db import User, LoginHistory, get_session

logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------------
def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt and return a UTF-8 string."""
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        logger.warning("Password verification error: %s", exc)
        return False


def is_strong_password(password: str) -> tuple[bool, str]:
    """Basic password-strength policy. Returns (is_valid, message)."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    return True, "OK"


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email.strip()))


# ---------------------------------------------------------------------------
# Account management
# ---------------------------------------------------------------------------
def signup_user(full_name: str, email: str, password: str, role: str = "Student") -> tuple[bool, str]:
    """Create a new user account. Returns (success, message)."""
    email = email.strip().lower()

    if not full_name.strip():
        return False, "Full name is required."
    if not is_valid_email(email):
        return False, "Please enter a valid email address."
    strong, msg = is_strong_password(password)
    if not strong:
        return False, msg

    session = get_session()
    try:
        existing = session.query(User).filter(User.email == email).first()
        if existing:
            return False, "An account with this email already exists."

        user = User(
            full_name=full_name.strip(),
            email=email,
            password_hash=hash_password(password),
            role=role,
        )
        session.add(user)
        session.commit()
        logger.info("New user registered: %s (%s)", email, role)
        return True, "Account created successfully. You can now log in."
    except Exception as exc:  # noqa: BLE001
        session.rollback()
        logger.exception("Signup failed for %s", email)
        return False, f"Signup failed due to a server error: {exc}"
    finally:
        session.close()


def login_user(email: str, password: str, ip_address: Optional[str] = None) -> tuple[bool, str, Optional[dict]]:
    """
    Validate credentials and record the attempt.
    Returns (success, message, user_dict_or_none).
    """
    email = email.strip().lower()
    session = get_session()
    try:
        user = session.query(User).filter(User.email == email).first()
        st.write("Entered Email:", email)

        if user:
            st.write("Database Email:", user.email)
            st.write("Stored Hash:", user.password_hash)
            st.write("Password Match:", verify_password(password, user.password_hash))
        else:
            st.write("User Not Found")
        
        success = bool(user) and user.is_active and verify_password(password, user.password_hash)

        session.add(LoginHistory(email=email, success=success, ip_address=ip_address))
        session.commit()

        if not user:
            return False, "No account found with this email.", None
        if not user.is_active:
            return False, "This account has been deactivated. Contact an administrator.", None
        if not success:
            return False, "Incorrect password. Please try again.", None

        user.last_login = dt.datetime.utcnow()
        session.commit()

        user_dict = {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
        }
        logger.info("Login success: %s", email)
        return True, "Login successful.", user_dict
    except Exception as exc:  # noqa: BLE001
        session.rollback()
        logger.exception("Login error for %s", email)
        return False, f"Login failed due to a server error: {exc}", None
    finally:
        session.close()


def generate_mock_otp() -> str:
    """Generate a mock 6-digit OTP (simulates SMS/email OTP delivery)."""
    return f"{random.randint(0, 999999):06d}"


def reset_password(email: str, new_password: str) -> tuple[bool, str]:
    """Reset a user's password after (mock) OTP verification."""
    strong, msg = is_strong_password(new_password)
    if not strong:
        return False, msg

    session = get_session()
    try:
        user = session.query(User).filter(User.email == email.strip().lower()).first()
        if not user:
            return False, "No account found with this email."
        user.password_hash = hash_password(new_password)
        session.commit()
        logger.info("Password reset for %s", email)
        return True, "Password reset successfully. Please log in with your new password."
    except Exception as exc:  # noqa: BLE001
        session.rollback()
        logger.exception("Password reset failed for %s", email)
        return False, f"Password reset failed: {exc}"
    finally:
        session.close()


def seed_default_admin() -> None:
    """Create a default admin account on first run, if none exists."""
    session = get_session()
    try:
        admin_exists = session.query(User).filter(User.role == "Admin").first()
        if admin_exists:
            return
        admin = User(
            full_name="Platform Administrator",
            email=DEFAULT_ADMIN_EMAIL.strip().lower(),
            password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
            role="Admin",
        )
        session.add(admin)
        session.commit()
        logger.info("Default admin account seeded: %s", DEFAULT_ADMIN_EMAIL)
    except Exception:  # noqa: BLE001
        session.rollback()
        logger.exception("Failed to seed default admin")
    finally:
        session.close()
