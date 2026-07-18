"""
database/db.py
---------------
SQLAlchemy models and session handling for the platform.

Tables
------
users              Registered accounts (student / faculty / admin)
login_history       Every login attempt (success/failure) for auditing
predictions         Every stress/wellness prediction ever made
journal_entries      Mood tracker / daily journal entries
"""

from __future__ import annotations

import datetime as dt
import logging

from sqlalchemy import (
    create_engine, Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session

from config import DATABASE_URL

logger = logging.getLogger(__name__)

Base = declarative_base()

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
    echo=False,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="Student")  # Student / Faculty / Admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    predictions = relationship("Prediction", back_populates="user", cascade="all, delete-orphan")
    journal_entries = relationship("JournalEntry", back_populates="user", cascade="all, delete-orphan")


class LoginHistory(Base):
    __tablename__ = "login_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(150), nullable=False)
    success = Column(Boolean, default=False)
    timestamp = Column(DateTime, default=dt.datetime.utcnow)
    ip_address = Column(String(50), nullable=True)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Snapshot of key inputs (full payload kept as JSON text for flexibility)
    input_json = Column(Text, nullable=False)

    stress_level = Column(String(20))
    stress_probability = Column(Float)
    burnout_risk = Column(Float)
    wellness_score = Column(Float)
    productivity_score = Column(Float)
    lifestyle_score = Column(Float)
    health_score = Column(Float)

    model_used = Column(String(50))
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    user = relationship("User", back_populates="predictions")


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    mood = Column(String(30))
    note = Column(Text)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    user = relationship("User", back_populates="journal_entries")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def init_db() -> None:
    """Create all tables if they do not already exist."""
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized at %s", DATABASE_URL)


def get_session() -> Session:
    """Return a new SQLAlchemy session. Caller is responsible for closing it."""
    return SessionLocal()
