"""Postgres access for ChaiCart: schema, seed data, queries."""

import os
import time

import psycopg

DB_URL = os.getenv("DATABASE_URL", "postgresql://chaicart:chai-secret-123@localhost:5432/shop")
PRODUCTS = [
    ("Masala Chai", "☕", 40, "Chai", "Kadak chai with ginger, cardamom & clove"),
    ("Kulhad Chai", "🍵", 55, "Chai", "Slow-brewed and served in a clay cup"),
    ("Samosa", "🥟", 25, "Snacks", "Crispy pastry with spiced potato filling"),
    ("Vada Pav", "🍔", 30, "Snacks", "Mumbai's favourite, with green chutney"),
    ("Bun Maska", "🍞", 35, "Snacks", "Soft bun loaded with butter"),
    ("Jalebi", "🍥", 80, "Sweets", "Hot, crispy and soaked in saffron syrup"),
    ("Ginger Biscuits", "🍪", 60, "Sweets", "Perfect chai-dunking partner"),
    ("Kulhad Set", "🏺", 250, "Merch", "Set of 4 handmade clay cups"),
]
COLUMNS = ("id", "name", "emoji", "price", "category", "description")


def connect() -> psycopg.Connection:
    return psycopg.connect(DB_URL, connect_timeout=3)


def init_db() -> None:
    """Create tables and seed the menu. Waits for Postgres on first boot."""
    for _ in range(10):  # try for about 30 seconds, then give up
        try:
            with connect() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS products (id SERIAL PRIMARY KEY, name TEXT,"
                    " emoji TEXT, price INT, category TEXT, description TEXT)"
                )
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS orders (id SERIAL PRIMARY KEY, total INT,"
                    " items INT, note TEXT, created_at TIMESTAMPTZ DEFAULT now())"
                )
                if not conn.execute("SELECT 1 FROM products LIMIT 1").fetchone():
                    sql = "INSERT INTO products (name, emoji, price, category, description)"
                    for row in PRODUCTS:
                        conn.execute(sql + " VALUES (%s, %s, %s, %s, %s)", row)
            return
        except psycopg.OperationalError:
            time.sleep(1)
    raise RuntimeError("database not reachable")


def fetch_products() -> list[dict]:
    with connect() as conn:
        conn.execute("SELECT pg_sleep(1.2)")  # simulates the expensive catalogue query
        rows = conn.execute(f"SELECT {', '.join(COLUMNS)} FROM products ORDER BY id").fetchall()
    return [dict(zip(COLUMNS, row, strict=True)) for row in rows]


def save_order(total: int, items: int, note: str) -> int:
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO orders (total, items, note) VALUES (%s, %s, %s) RETURNING id",
            (total, items, note),
        ).fetchone()
    return row[0]


def recent_orders() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, total, items, to_char(created_at, 'HH24:MI') FROM orders"
            " ORDER BY id DESC LIMIT 5"
        ).fetchall()
    return [{"id": r[0], "total": r[1], "items": r[2], "time": r[3]} for r in rows]
