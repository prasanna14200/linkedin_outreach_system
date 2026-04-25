import streamlit as st
from sqlalchemy import text

from backend.db.session import SessionLocal

st.title("LinkedIn Agent Dashboard")


def get_stats():
    with SessionLocal() as db:
        contacted = db.execute(
            text("SELECT COUNT(*) FROM people WHERE status = 'contacted'")
        ).scalar()
        replies = db.execute(
            text("SELECT COUNT(*) FROM messages WHERE reply_received IS NOT NULL")
        ).scalar()
        return contacted, replies


try:
    contacted, replies = get_stats()
except Exception as e:
    st.error(f"Could not load dashboard stats: {e}")
else:
    st.metric("People Contacted Today", contacted)
    st.metric("Replies Received", replies)