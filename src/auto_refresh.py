"""Check once per completed market day while the local app is used."""
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
import json
import streamlit as st
from .daily import DATA


def due_day(now):
    return (now-timedelta(hours=19)).date()


@st.cache_resource
def worker():
    return ThreadPoolExecutor(max_workers=1)


@st.cache_resource(max_entries=1)
def trigger(day):
    from .refresh import refresh
    return worker().submit(refresh)


def check():
    now=datetime.now(timezone(timedelta(hours=5,minutes=30)))
    due=due_day(now)
    stats=json.loads((DATA/"coverage.json").read_text())
    if min(stats.get("venue_end",{"both":stats["end"]}).values())>=due.isoformat():
        return
    future=trigger(due)
    if not future.done():
        st.caption("Checking public market files in the background. Showing saved prices.")
    elif future.exception():
        st.warning("Market refresh failed. Showing the last saved dataset.")
