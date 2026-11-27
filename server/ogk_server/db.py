"""Kết nối SQLite (chế độ WAL) và phiên làm việc SQLAlchemy."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event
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
    """Đưa cơ sở dữ liệu lên lược đồ mới nhất bằng Alembic (`migrate.py`): tạo mới nếu chưa có, hoặc áp các migration còn thiếu."""
    from .migrate import upgrade

    upgrade(engine)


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
