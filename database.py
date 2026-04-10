import sqlite3
import json

DB_NAME = "support.db"


# ================= CONNECTION =================

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    cursor = conn.cursor()
    return conn, cursor


conn, cursor = get_connection()


# ================= CREATE TABLE =================

cursor.execute("""
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    user_id INTEGER,
    issue TEXT,
    status TEXT,
    data TEXT,
    messages TEXT,
    priority TEXT,
    closed_at TEXT,
    reopen_count INTEGER DEFAULT 0,
    reopen_reason TEXT,
    reopen_proof TEXT
)
""")

conn.commit()


# ================= FUNCTIONS =================

def insert_ticket(
    ticket_id,
    user_id,
    issue,
    status,
    data,
    messages,
    priority
):

    cursor.execute("""
    INSERT INTO tickets
    (ticket_id, user_id, issue, status, data, messages, priority)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        ticket_id,
        user_id,
        issue,
        status,
        data,
        messages,
        priority
    ))

    conn.commit()


def get_ticket(ticket_id):

    cursor.execute(
        "SELECT * FROM tickets WHERE ticket_id=?",
        (ticket_id,)
    )

    return cursor.fetchone()


def get_open_ticket(user_id):

    cursor.execute("""
    SELECT * FROM tickets
    WHERE user_id=? AND status IN ('OPEN','REOPENED','REVIEW')
    """, (user_id,))

    return cursor.fetchone()


def update_status(ticket_id, status):

    cursor.execute("""
    UPDATE tickets
    SET status=?
    WHERE ticket_id=?
    """, (status, ticket_id))

    conn.commit()


def close_ticket(ticket_id, closed_at):

    cursor.execute("""
    UPDATE tickets
    SET status='CLOSED',
        closed_at=?
    WHERE ticket_id=?
    """, (closed_at, ticket_id))

    conn.commit()


def reopen_ticket(ticket_id, reason, proof):

    cursor.execute("""
    UPDATE tickets
    SET status='REOPENED',
        reopen_count=reopen_count+1,
        reopen_reason=?,
        reopen_proof=?
    WHERE ticket_id=?
    """, (reason, proof, ticket_id))

    conn.commit()


def save_messages(ticket_id, msg_json):

    cursor.execute("""
    UPDATE tickets
    SET messages=?
    WHERE ticket_id=?
    """, (msg_json, ticket_id))

    conn.commit()
