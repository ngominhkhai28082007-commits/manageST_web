"""Môi trường Alembic. Hai cách chạy:

1. Từ máy chủ (`migrate.upgrade`): truyền sẵn kết nối qua `config.attributes["connection"]`, dùng cho cả cơ sở dữ liệu trong bộ nhớ của test.
2. Dòng lệnh (`alembic upgrade head`, `alembic revision --autogenerate -m "..."` trong thư mục server/): lấy địa chỉ từ OGK_DATABASE_URL.
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context

from ogk_server import models  # noqa: F401 - nạp các bảng vào Base.metadata để autogenerate so sánh
from ogk_server.config import Settings
from ogk_server.db import Base, make_engine

config = context.config
if config.config_file_name is not None and config.attributes.get("connection") is None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _configure(connection) -> None:  # noqa: ANN001
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        render_as_batch=True,  # SQLite chỉ đổi được bảng bằng cách dựng lại: batch lo việc đó
    )


def run_migrations_online() -> None:
    connection = config.attributes.get("connection")
    if connection is not None:
        _configure(connection)
        with context.begin_transaction():
            context.run_migrations()
        return
    engine = make_engine(Settings().database_url)
    with engine.connect() as connection:
        _configure(connection)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
