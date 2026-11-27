"""Đưa cơ sở dữ liệu lên lược đồ mới nhất bằng Alembic. Gọi lúc máy chủ khởi động (`db.init_db`); cũng chạy được bằng tay: `alembic upgrade head`."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, inspect

from . import legacy

SCRIPT_DIR = Path(__file__).parent / "migrations"


def _config(conn: Connection) -> Config:
    config = Config()
    config.set_main_option("script_location", str(SCRIPT_DIR))
    config.attributes["connection"] = conn  # env.py dùng đúng kết nối này (cũng là cách chạy trên cơ sở dữ liệu trong bộ nhớ của test)
    return config


def upgrade(engine: Engine) -> None:
    """Cơ sở dữ liệu mới: chạy mọi migration từ đầu. Cơ sở dữ liệu có từ trước Alembic (có bảng nhưng chưa có `alembic_version`): vá lược đồ
    cũ một lần (`legacy.py`), đánh dấu là đã ở bản mới nhất, rồi chạy tiếp như bình thường. Chạy lại nhiều lần không làm gì thêm."""
    with engine.begin() as conn:
        tables = set(inspect(conn).get_table_names())
        config = _config(conn)
        if tables and "alembic_version" not in tables:  # có bảng mà chưa có dấu bản: cơ sở dữ liệu tạo trước Alembic
            legacy.bring_to_current(conn)
            command.stamp(config, "head")
        else:
            command.upgrade(config, "head")
