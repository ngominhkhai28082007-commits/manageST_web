"""Kết nối SQLite (chế độ WAL) và phiên làm việc SQLAlchemy."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> Engine:
    memory = url.endswith(":memory:") or url in {"sqlite://", "sqlite:///"}
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False},
        # Cơ sở dữ liệu trong bộ nhớ chỉ tồn tại trong một kết nối: dùng chung một kết nối cho cả test.
        poolclass=StaticPool if memory else None,
    )

    @event.listens_for(engine, "connect")
    def _pragmas(dbapi_connection, _record) -> None:  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        # WAL: đọc và ghi không chặn nhau, phù hợp khi agent ghi sự kiện còn dashboard đang đọc báo cáo.
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()

    return engine


def init_db(engine: Engine) -> None:
    """Tạo bảng còn thiếu và thêm cột mới vào bảng đã có.

    `create_all` chỉ tạo bảng chưa có, không bao giờ thêm cột vào bảng cũ; file DB tạo từ bản trước sẽ thiếu cột và
    lỗi ở lần ghi đầu tiên. Dự án chưa dùng migration nên các cột thêm sau nằm ở danh sách `ADDED_COLUMNS`.
    """
    from . import models  # noqa: F401 - nạp các bảng để create_all biết

    _migrate_usage_events(engine)
    Base.metadata.create_all(engine)
    existing = {name: {c["name"] for c in inspect(engine).get_columns(name)} for name in inspect(engine).get_table_names()}
    with engine.begin() as conn:
        for table, column, ddl_type in ADDED_COLUMNS:
            if column not in existing.get(table, {column}):
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_type}"))


def _migrate_usage_events(engine: Engine) -> None:
    """Bảng sự kiện bản cũ (at, kind app|domain, name, minutes) đổi sang lược đồ của đề F3.1 (ts, type, subject, duration_sec,
    policy_id), giữ nguyên dữ liệu: app -> app_stop, domain -> domain_query, số phút -> số giây."""
    if "usage_events" not in inspect(engine).get_table_names():
        return
    columns = {c["name"] for c in inspect(engine).get_columns("usage_events")}
    if "kind" not in columns:
        return
    with engine.begin() as conn:
        for old, new in (("at", "ts"), ("kind", "type"), ("name", "subject"), ("minutes", "duration_sec")):
            conn.execute(text(f"ALTER TABLE usage_events RENAME COLUMN {old} TO {new}"))
        conn.execute(text("ALTER TABLE usage_events ADD COLUMN policy_id INTEGER"))
        conn.execute(text("UPDATE usage_events SET duration_sec = duration_sec * 60"))
        conn.execute(text("UPDATE usage_events SET type = 'app_stop' WHERE type = 'app'"))
        conn.execute(text("UPDATE usage_events SET type = 'domain_query' WHERE type = 'domain'"))


#: (bảng, cột, kiểu SQL) của các cột thêm sau lần phát hành đầu.
ADDED_COLUMNS = [("audit", "ip", "VARCHAR(45)"), ("devices", "parent_locked", "BOOLEAN NOT NULL DEFAULT 0"), ("devices", "fingerprint", "VARCHAR(64)"),
                 ("accounts", "role", "VARCHAR(16) NOT NULL DEFAULT 'parent'"), ("devices", "paused_until", "DATETIME"),
                 ("accounts", "totp_secret", "TEXT"), ("accounts", "totp_pending", "TEXT"), ("accounts", "totp_last_step", "INTEGER")]


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, autoflush=True)


def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Một phiên cho mỗi yêu cầu: thành công thì commit, lỗi thì hoàn tác toàn bộ."""
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
