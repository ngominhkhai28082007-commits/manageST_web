"""Đưa cơ sở dữ liệu tạo TRƯỚC khi dùng Alembic (bằng `create_all`, không có bảng `alembic_version`) về đúng lược đồ hiện tại.

Bản cũ không có migration: `create_all` chỉ tạo bảng chưa có, không thêm cột vào bảng đã có, nên các cột thêm sau nằm ở `ADDED_COLUMNS`,
và bảng sự kiện đổi lược đồ một lần (`_migrate_usage_events`). Chỉ chạy đúng một lần cho mỗi cơ sở dữ liệu cũ (rồi nó được đánh dấu bản
hiện tại và từ đó chỉ theo Alembic). Cơ sở dữ liệu mới không bao giờ đi qua đây; thay đổi lược đồ từ nay viết thành migration trong
`migrations/versions/`, không thêm vào `ADDED_COLUMNS`.
"""

from __future__ import annotations

from sqlalchemy import Connection, inspect, text

from .db import Base

#: (bảng, cột, kiểu SQL) của các cột thêm sau lần phát hành đầu, tính tới ngày dùng Alembic (27/11/2026).
ADDED_COLUMNS = [
    ("audit", "ip", "VARCHAR(45)"),
    ("devices", "parent_locked", "BOOLEAN NOT NULL DEFAULT 0"),
    ("devices", "fingerprint", "VARCHAR(64)"),
    ("accounts", "role", "VARCHAR(16) NOT NULL DEFAULT 'parent'"),
    ("devices", "paused_until", "DATETIME"),
    ("accounts", "totp_secret", "TEXT"),
    ("accounts", "totp_pending", "TEXT"),
    ("accounts", "totp_last_step", "INTEGER"),
]


def bring_to_current(conn: Connection) -> None:
    """Vá cột còn thiếu, đổi lược đồ bảng sự kiện cũ, rồi tạo các bảng chưa có theo model hiện tại."""
    from . import models  # noqa: F401 - nạp các bảng để create_all biết

    _migrate_usage_events(conn)
    Base.metadata.create_all(conn)
    existing = {name: {c["name"] for c in inspect(conn).get_columns(name)} for name in inspect(conn).get_table_names()}
    for table, column, ddl_type in ADDED_COLUMNS:
        if column not in existing.get(table, {column}):
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_type}"))


def _migrate_usage_events(conn: Connection) -> None:
    """Bảng sự kiện bản cũ (at, kind app|domain, name, minutes) đổi sang lược đồ của đề F3.1 (ts, type, subject, duration_sec,
    policy_id), giữ nguyên dữ liệu: app -> app_stop, domain -> domain_query, số phút -> số giây."""
    if "usage_events" not in inspect(conn).get_table_names():
        return
    columns = {c["name"] for c in inspect(conn).get_columns("usage_events")}
    if "kind" not in columns:
        return
    for old, new in (("at", "ts"), ("kind", "type"), ("name", "subject"), ("minutes", "duration_sec")):
        conn.execute(text(f"ALTER TABLE usage_events RENAME COLUMN {old} TO {new}"))
    conn.execute(text("ALTER TABLE usage_events ADD COLUMN policy_id INTEGER"))
    conn.execute(text("UPDATE usage_events SET duration_sec = duration_sec * 60"))
    conn.execute(text("UPDATE usage_events SET type = 'app_stop' WHERE type = 'app'"))
    conn.execute(text("UPDATE usage_events SET type = 'domain_query' WHERE type = 'domain'"))
