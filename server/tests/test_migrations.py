"""Alembic (migrations/): cơ sở dữ liệu mới, cơ sở dữ liệu có từ trước Alembic, và bản migration không lệch khỏi model."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from ogk_server import migrate, models  # noqa: F401 - nạp bảng vào Base.metadata
from ogk_server.db import Base, init_db, make_engine

SERVER_DIR = Path(__file__).resolve().parent.parent


def head() -> str:
    from alembic.config import Config

    config = Config()
    config.set_main_option("script_location", str(migrate.SCRIPT_DIR))
    return ScriptDirectory.from_config(config).get_current_head()


def test_a_new_database_is_built_by_the_migrations_and_matches_the_models_exactly(tmp_path) -> None:  # noqa: ANN001
    """Quên viết migration khi sửa model thì test này đỏ: `alembic revision --autogenerate -m "..."` rồi xem lại bản sinh ra."""
    engine = make_engine(f"sqlite:///{tmp_path / 'moi.db'}")
    init_db(engine)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar() == head()
        diff = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata)
    assert diff == []


def test_running_it_again_changes_nothing(tmp_path) -> None:  # noqa: ANN001
    engine = make_engine(f"sqlite:///{tmp_path / 'moi.db'}")
    init_db(engine)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO accounts (id, username, token_epoch, role, display_name, created_at) VALUES ('acc_1', 'an', 0, 'parent', 'An', '2026-11-27 00:00:00')"))
    init_db(engine)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT username FROM accounts")).scalars().all() == ["an"]


def test_a_database_made_before_alembic_is_patched_once_stamped_and_keeps_its_rows(tmp_path) -> None:  # noqa: ANN001
    engine = make_engine(f"sqlite:///{tmp_path / 'cu.db'}")
    Base.metadata.create_all(engine)  # đúng cách bản cũ tạo cơ sở dữ liệu
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO accounts (id, username, token_epoch, role, display_name, created_at) VALUES ('acc_1', 'an', 0, 'parent', 'An', '2026-11-27 00:00:00')"))
        conn.execute(text("DROP TABLE backup_codes"))  # bản cũ chưa có bảng này
        conn.execute(text("ALTER TABLE audit DROP COLUMN ip"))  # cũng chưa có cột này
    assert "alembic_version" not in inspect(engine).get_table_names()

    init_db(engine)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar() == head()
        assert conn.execute(text("SELECT username FROM accounts")).scalars().all() == ["an"]
        assert "ip" in {c["name"] for c in inspect(conn).get_columns("audit")}
        assert "backup_codes" in inspect(conn).get_table_names()
        assert compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata) == []


def test_the_alembic_command_line_reads_the_database_from_the_environment(tmp_path) -> None:  # noqa: ANN001
    db = tmp_path / "cli.db"
    env = {**os.environ, "OGK_DATABASE_URL": f"sqlite:///{db}", "PYTHONUTF8": "1"}
    run = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=SERVER_DIR, env=env, capture_output=True, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    current = subprocess.run([sys.executable, "-m", "alembic", "current"], cwd=SERVER_DIR, env=env, capture_output=True, encoding="utf-8")
    assert head() in current.stderr + current.stdout
