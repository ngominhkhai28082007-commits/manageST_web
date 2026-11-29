"""Kho dữ liệu cục bộ (SQLite): "sổ tay" của agent.

Giữ: thông tin ghép nối, bản chính sách gần nhất (để vẫn áp dụng được khi mất mạng), số giây đã dùng theo ngày và ứng dụng,
số giây ước lượng theo trang web (chỉ tên miền cấp hai), và hàng đợi sự kiện chờ gửi. Không có tiêu đề cửa sổ, nội dung
hay địa chỉ trang (Quy định 4)."""

from __future__ import annotations

import base64
import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import dpapi
from .clock import iso

#: Loại sự kiện mang thời lượng -> (bảng đếm giây, cột tên): app_stop theo ứng dụng, domain_query theo trang web (D6).
COUNTERS = {"app_stop": ("usage", "app"), "domain_query": ("site_usage", "site")}
#: Các bảng chứa dữ liệu về trẻ: "Xóa toàn bộ dữ liệu" và thu hồi xóa hết.
COLLECTED_TABLES = ("usage", "site_usage", "outbox", "bonus", "clock_changes", "app_hashes", "elsewhere")

#: Giá trị bắt đầu bằng chữ này là bí mật đã mã hóa DPAPI (phần sau là base64 của khối mã hóa).
SECRET_PREFIX = "dpapi:"

SCHEMA = """
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS usage (
    day TEXT NOT NULL, app TEXT NOT NULL, seconds REAL NOT NULL DEFAULT 0, reported REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (day, app)
);
CREATE TABLE IF NOT EXISTS site_usage (
    day TEXT NOT NULL, site TEXT NOT NULL, seconds REAL NOT NULL DEFAULT 0, reported REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (day, site)
);
CREATE TABLE IF NOT EXISTS outbox (
    seq INTEGER PRIMARY KEY AUTOINCREMENT, client_event_id TEXT NOT NULL UNIQUE,
    ts TEXT NOT NULL, type TEXT NOT NULL, subject TEXT NOT NULL, duration_sec INTEGER NOT NULL DEFAULT 0, policy_id INTEGER
);
CREATE TABLE IF NOT EXISTS bonus (day TEXT PRIMARY KEY, minutes INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS elsewhere (day TEXT NOT NULL, app TEXT NOT NULL, seconds REAL NOT NULL, PRIMARY KEY (day, app));
CREATE TABLE IF NOT EXISTS allowance (app_id TEXT PRIMARY KEY, until TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS applied (command_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS app_hashes (sha256 TEXT PRIMARY KEY, app TEXT NOT NULL, reported INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS clock_changes (
    seq INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, shift_seconds INTEGER NOT NULL, source TEXT NOT NULL
);
"""


@dataclass(frozen=True)
class Credentials:
    server_url: str
    device_id: str
    token: str
    #: Chứng chỉ ghim lúc ghép nối (PEM): của máy chủ, hoặc CA của gia đình (đề F5.3). None: máy ghép nối trước E1, hoặc http tới chính máy này.
    server_cert: str | None = None


class LocalStore:
    def __init__(self, path: Path | str) -> None:
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(path))
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.executescript(SCHEMA)
        self._migrate_outbox()

    def _migrate_outbox(self) -> None:
        """Hàng đợi bản cũ (at, kind app|blocked_app|locked, name, minutes) đổi sang lược đồ của đề F3.1, giữ các sự kiện chưa gửi."""
        columns = {row["name"] for row in self._db.execute("PRAGMA table_info(outbox)")}
        if "kind" not in columns:
            return
        with self._db:
            for old, new in (("at", "ts"), ("kind", "type"), ("name", "subject"), ("minutes", "duration_sec")):
                self._db.execute(f"ALTER TABLE outbox RENAME COLUMN {old} TO {new}")  # noqa: S608 - tên cột cố định
            self._db.execute("ALTER TABLE outbox ADD COLUMN policy_id INTEGER")
            self._db.execute("UPDATE outbox SET duration_sec = duration_sec * 60, type = 'app_stop' WHERE type = 'app'")

    def close(self) -> None:
        self._db.close()

    # ---- giá trị đơn lẻ -----------------------------------------------------------------

    def _get(self, key: str) -> str | None:
        row = self._db.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def _set(self, key: str, value: str) -> None:
        with self._db:
            self._db.execute("INSERT INTO kv (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))

    # ---- ghép nối và trạng thái -----------------------------------------------------------

    @property
    def state(self) -> str:
        """unpaired: chưa ghép nối. active: đang được quản lý. revoked: đã thu hồi hoặc đã gỡ, ngừng ghi mọi thứ."""
        return self._get("state") or "unpaired"

    # ---- bí mật: mã hóa bằng DPAPI trước khi ghi xuống tệp (đề F5.5) ----------------------------------

    def _get_secret(self, key: str) -> str | None:
        """Đọc một bí mật. Sổ tay cũ còn chữ thường thì mã hóa lại ngay. Không giải mã được (sổ tay chép từ máy khác) thì như chưa có."""
        raw = self._get(key)
        if raw is None:
            return None
        if raw.startswith(SECRET_PREFIX):
            try:
                return dpapi.unprotect(base64.b64decode(raw[len(SECRET_PREFIX):])).decode("utf-8")
            except (OSError, ValueError):
                return None
        if dpapi.AVAILABLE:
            self._set(key, self._seal(raw))
        return raw

    @staticmethod
    def _seal(value: str) -> str:
        if not dpapi.AVAILABLE:
            return value
        return SECRET_PREFIX + base64.b64encode(dpapi.protect(value.encode("utf-8"))).decode("ascii")

    def save_credentials(self, server_url: str, device_id: str, token: str, server_cert: str | None = None) -> None:
        """Chứng chỉ ghim không phải bí mật (máy chủ trình nó cho mọi người) nên không mã hóa; thứ cần là không ai sửa được,
        do ACL của thư mục ProgramData lo (F5.7)."""
        values = (("server_url", server_url), ("device_id", device_id), ("token", self._seal(token)), ("server_cert", server_cert or ""), ("state", "active"))
        with self._db:
            for key, value in values:
                self._db.execute("INSERT INTO kv (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))

    def credentials(self) -> Credentials | None:
        server_url, device_id, token = self._get("server_url"), self._get("device_id"), self._get_secret("token")
        if not (server_url and device_id and token):
            return None
        return Credentials(server_url, device_id, token, self._get("server_cert") or None)

    # ---- chính sách ----------------------------------------------------------------------

    def save_policy(self, version: int, data: dict, signature: str | None = None) -> None:
        """Lưu đúng bản máy chủ đã ký (cả chữ ký), để mỗi lần đọc lại còn kiểm được là chưa ai sửa (đề F4.3)."""
        with self._db:
            for key, value in (("policy", json.dumps(data)), ("policy_version", str(version)), ("policy_sig", signature or "")):
                self._db.execute("INSERT INTO kv (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))

    def policy_signature(self) -> str | None:
        return self._get("policy_sig") or None

    def forget_policy_version(self) -> None:
        """Bản đang giữ không đáng tin: coi như chưa có bản nào, để lần đồng bộ sau tải lại bản đúng từ máy chủ."""
        self._set("policy_version", "0")

    def last_contact(self) -> datetime | None:
        """Lần cuối nói chuyện được với máy chủ, theo giờ thật của agent. Giữ qua các lần khởi động lại."""
        raw = self._get("last_contact")
        return datetime.fromisoformat(raw.replace("Z", "+00:00")) if raw else None

    def save_last_contact(self, moment: datetime) -> None:
        self._set("last_contact", iso(moment))

    def policy_key(self) -> bytes | None:
        raw = self._get_secret("policy_key")
        return base64.b64decode(raw) if raw else None

    def save_policy_key(self, key: bytes) -> None:
        self._set("policy_key", self._seal(base64.b64encode(key).decode("ascii")))

    def policy(self) -> dict | None:
        raw = self._get("policy")
        return json.loads(raw) if raw else None

    def policy_version(self) -> int:
        return int(self._get("policy_version") or 0)

    # ---- giờ thưởng và cho mở tạm ---------------------------------------------------------------

    def bonus_for(self, day: str) -> int:
        row = self._db.execute("SELECT minutes FROM bonus WHERE day = ?", (day,)).fetchone()
        return row["minutes"] if row else 0

    def add_bonus(self, day: str, minutes: int) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO bonus (day, minutes) VALUES (?, ?) ON CONFLICT(day) DO UPDATE SET minutes = minutes + excluded.minutes", (day, minutes)
            )

    def raise_bonus(self, day: str, minutes: int) -> None:
        """Máy chủ báo giờ thưởng hôm nay: chỉ nâng lên, không bao giờ hạ thấp giờ agent đã áp dụng (lệnh có thể chưa kịp ghi lên máy chủ)."""
        with self._db:
            self._db.execute(
                "INSERT INTO bonus (day, minutes) VALUES (?, ?) ON CONFLICT(day) DO UPDATE SET minutes = MAX(minutes, excluded.minutes)", (day, minutes)
            )

    def allow_app(self, app_id: str, until: datetime) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO allowance (app_id, until) VALUES (?, ?) ON CONFLICT(app_id) DO UPDATE SET until = excluded.until", (app_id, iso(until))
            )

    def allowed_apps(self, now: datetime) -> set[str]:
        rows = self._db.execute("SELECT app_id FROM allowance WHERE until > ?", (iso(now),))
        return {row["app_id"] for row in rows}

    def parent_locked(self) -> bool:
        """Phụ huynh đã bấm "Khóa ngay" và chưa mở khóa. Nằm trong sổ tay nên tắt mở agent hay mất mạng vẫn khóa."""
        return self._get("parent_lock") == "1"

    def set_parent_lock(self, locked: bool) -> None:
        self._set("parent_lock", "1" if locked else "0")

    def paused_until(self) -> datetime | None:
        """"Tạm nghỉ của phụ huynh" kéo tới lúc nào (giờ thật, UTC). Nằm trong sổ tay nên tắt mở agent không làm mất hay kéo dài."""
        raw = self._get("paused_until")
        return datetime.fromisoformat(raw.replace("Z", "+00:00")) if raw else None

    def set_paused_until(self, until: datetime | None) -> None:
        self._set("paused_until", iso(until) if until else "")

    def mark_applied(self, command_id: str) -> None:
        """Nhớ lệnh nào đã áp dụng xong. Agent sập trước khi kịp báo "đã áp dụng" thì lệnh quay lại, nhưng không được cộng giờ lần nữa."""
        with self._db:
            self._db.execute("INSERT OR IGNORE INTO applied (command_id) VALUES (?)", (command_id,))

    def was_applied(self, command_id: str) -> bool:
        return self._db.execute("SELECT 1 FROM applied WHERE command_id = ?", (command_id,)).fetchone() is not None

    # ---- giờ máy bị chỉnh (F1.5) ----------------------------------------------------------------

    def clock_offset(self) -> float:
        """Số giây cộng vào giờ máy để ra giờ thật. Giữ qua các lần khởi động lại agent."""
        return float(self._get("clock_offset") or 0)

    def save_clock_offset(self, seconds: float) -> None:
        self._set("clock_offset", repr(seconds))

    def add_clock_change(self, at: str, shift_seconds: int, source: str) -> None:
        """Xếp hàng một lần giờ máy bị chỉnh, chờ gửi kèm heartbeat. Mất mạng thì vẫn nằm đây cho tới khi gửi được."""
        with self._db:
            self._db.execute("INSERT INTO clock_changes (at, shift_seconds, source) VALUES (?, ?, ?)", (at, shift_seconds, source))

    def clock_changes(self, limit: int) -> list[tuple[int, dict]]:
        rows = self._db.execute("SELECT seq, at, shift_seconds, source FROM clock_changes ORDER BY seq LIMIT ?", (limit,))
        return [(r["seq"], {"at": r["at"], "shiftSeconds": r["shift_seconds"], "source": r["source"]}) for r in rows]

    def delete_clock_changes(self, seqs: list[int]) -> None:
        with self._db:
            self._db.executemany("DELETE FROM clock_changes WHERE seq = ?", [(s,) for s in seqs])

    # ---- dấu vân tay tệp chương trình (F2.1) ---------------------------------------------------------------

    def add_app_hash(self, app: str, sha256: str) -> None:
        """Mã băm chưa có trong chính sách: ghi lại để gửi kèm heartbeat cho máy chủ học. Gặp lại thì bỏ qua."""
        with self._db:
            self._db.execute("INSERT OR IGNORE INTO app_hashes (sha256, app) VALUES (?, ?)", (sha256, app))

    def unreported_app_hashes(self, limit: int) -> list[dict]:
        rows = self._db.execute("SELECT app, sha256 FROM app_hashes WHERE reported = 0 LIMIT ?", (limit,))
        return [{"app": r["app"], "sha256": r["sha256"]} for r in rows]

    def mark_app_hashes_reported(self, hashes: list[str]) -> None:
        with self._db:
            self._db.executemany("UPDATE app_hashes SET reported = 1 WHERE sha256 = ?", [(h,) for h in hashes])

    # ---- số giây đã dùng ----------------------------------------------------------------------

    def add_usage(self, day: str, app: str, seconds: float) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO usage (day, app, seconds) VALUES (?, ?, ?) ON CONFLICT(day, app) DO UPDATE SET seconds = seconds + excluded.seconds",
                (day, app, seconds),
            )

    def usage_seconds(self, day: str) -> dict[str, float]:
        rows = self._db.execute("SELECT app, seconds FROM usage WHERE day = ?", (day,))
        return {row["app"]: row["seconds"] for row in rows}

    def save_usage_elsewhere(self, day: str, by_app: dict[str, float]) -> None:
        """Máy chủ báo số giây trẻ đã dùng hôm nay trên các máy khác: thay hẳn bản cũ của ngày đó (máy chủ luôn gửi đủ)."""
        with self._db:
            self._db.execute("DELETE FROM elsewhere WHERE day = ?", (day,))
            self._db.executemany("INSERT INTO elsewhere (day, app, seconds) VALUES (?, ?, ?)", [(day, app, float(sec)) for app, sec in by_app.items()])

    def usage_elsewhere(self, day: str) -> dict[str, float]:
        rows = self._db.execute("SELECT app, seconds FROM elsewhere WHERE day = ?", (day,))
        return {row["app"]: row["seconds"] for row in rows}

    def add_site_usage(self, day: str, site: str, seconds: float) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO site_usage (day, site, seconds) VALUES (?, ?, ?) "
                "ON CONFLICT(day, site) DO UPDATE SET seconds = seconds + excluded.seconds",
                (day, site, seconds),
            )

    def site_seconds(self, day: str) -> dict[str, float]:
        rows = self._db.execute("SELECT site, seconds FROM site_usage WHERE day = ?", (day,))
        return {row["site"]: row["seconds"] for row in rows}

    def unreported_rows(self, type_: str = "app_stop") -> list[tuple[str, str, float]]:
        table, column = COUNTERS[type_]
        rows = self._db.execute(
            f"SELECT day, {column} AS name, seconds - reported AS pending FROM {table} WHERE seconds - reported > 0 ORDER BY day, name"  # noqa: S608 - tên cố định
        )
        return [(row["day"], row["name"], row["pending"]) for row in rows]

    # ---- hàng đợi sự kiện ---------------------------------------------------------------------

    def report(self, day: str, name: str, minutes: int, at: str, event_id: str, policy_id: int | None = None, type_: str = "app_stop") -> None:
        """Chuyển `minutes` phút tròn của một ứng dụng (app_stop) hay một trang (domain_query) vào hàng đợi, và đánh dấu đã báo,
        trong CÙNG một giao dịch: mất điện giữa chừng thì hoặc cả hai xảy ra, hoặc không gì cả (không mất phút nào, cũng không báo trùng)."""
        table, column = COUNTERS[type_]
        with self._db:
            self._db.execute(
                "INSERT INTO outbox (client_event_id, ts, type, subject, duration_sec, policy_id) VALUES (?, ?, ?, ?, ?, ?)",
                (event_id, at, type_, name, minutes * 60, policy_id),
            )
            self._db.execute(
                f"UPDATE {table} SET reported = reported + ? WHERE day = ? AND {column} = ?", (minutes * 60, day, name)  # noqa: S608 - tên cố định
            )

    def queue_event(self, type_: str, subject: str, at: str, event_id: str, policy_id: int | None = None) -> None:
        """Sự kiện không có thời lượng (đề F3.1): blocked_app, locked, quota_warning. Đi chung hàng đợi gửi bù với số phút dùng."""
        with self._db:
            self._db.execute(
                "INSERT INTO outbox (client_event_id, ts, type, subject, duration_sec, policy_id) VALUES (?, ?, ?, ?, 0, ?)",
                (event_id, at, type_, subject[:255], policy_id),
            )

    def outbox_batch(self, limit: int) -> list[dict]:
        rows = self._db.execute("SELECT client_event_id, ts, type, subject, duration_sec, policy_id FROM outbox ORDER BY seq LIMIT ?", (limit,))
        return [
            {"clientEventId": r["client_event_id"], "ts": r["ts"], "type": r["type"], "subject": r["subject"], "durationSec": r["duration_sec"], "policyId": r["policy_id"]}
            for r in rows
        ]

    def outbox_delete(self, event_ids: list[str]) -> None:
        with self._db:
            self._db.executemany("DELETE FROM outbox WHERE client_event_id = ?", [(i,) for i in event_ids])

    def outbox_count(self) -> int:
        return self._db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0]

    # ---- xóa ----------------------------------------------------------------------------------

    def wipe_collected(self) -> None:
        """Lệnh "Xóa toàn bộ dữ liệu": bỏ số giờ đã dùng, hàng đợi, giờ thưởng (máy chủ cũng đặt giờ thưởng về 0) và các lần đổi giờ chưa gửi.
        Giữ thông tin ghép nối và chính sách vì các thứ đó không phải dữ liệu về trẻ."""
        with self._db:
            for table in COLLECTED_TABLES:
                self._db.execute(f"DELETE FROM {table}")  # noqa: S608 - tên bảng cố định, không lấy từ bên ngoài

    def stop_managing(self) -> None:
        """Bị thu hồi hoặc gỡ: bỏ mọi thứ đã thu thập và ngừng hẳn. Giữ token để màn hình còn đọc được trạng thái "Đã thu hồi"."""
        self.wipe_collected()
        with self._db:
            self._db.execute("DELETE FROM allowance")
        self._set("state", "revoked")

    def unpair(self) -> None:
        """Token không còn hợp lệ hoặc trẻ tự gỡ: xóa sạch, về lại trạng thái chưa ghép nối."""
        with self._db:
            for table in ("kv", "allowance", "applied", *COLLECTED_TABLES):
                self._db.execute(f"DELETE FROM {table}")  # noqa: S608 - tên bảng cố định, không lấy từ bên ngoài

    def prune(self, keep_from: str) -> None:
        """Quên số giây và giờ thưởng của các ngày cũ hơn `keep_from` (agent chỉ cần hôm nay; máy chủ đã giữ bản gửi lên)."""
        with self._db:
            self._db.execute("DELETE FROM usage WHERE day < ?", (keep_from,))
            self._db.execute("DELETE FROM site_usage WHERE day < ?", (keep_from,))
            self._db.execute("DELETE FROM bonus WHERE day < ?", (keep_from,))
            self._db.execute("DELETE FROM elsewhere WHERE day < ?", (keep_from,))
