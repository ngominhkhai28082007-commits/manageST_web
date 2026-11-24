"""Dữ liệu mẫu để thử máy chủ: `python -m ogk_server.seed`.

Tạo một tài khoản demo (an.me / matkhau123), một trẻ có chính sách đầy đủ và 7 ngày số liệu sử dụng.
Chỉ chạy khi bật OGK_DEV_MODE: tài khoản có mật khẩu ai cũng biết mà nằm trên máy chủ thật thì ai cũng đăng nhập được.
Không bao giờ tự chạy lúc máy chủ khởi động; chạy nhiều lần cũng không tạo trùng.
"""

from __future__ import annotations

import copy
from datetime import timedelta

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from .categories import DEFAULT_RULES
from .clock import Clock, days_back
from .config import Settings
from .db import init_db, make_engine
from .models import Account, Child, UsageEvent
from .security import hash_password
from .services import policy as policy_service

DEMO_USERNAME = "an.me"
DEMO_PHONE = "0912345678"
DEMO_PASSWORD = "matkhau123"

#: Chính sách mẫu: quota khác nhau T7/CN, một khung giờ ngủ, vài ứng dụng đủ ba loại quy tắc và một tên miền bị chặn.
SAMPLE_POLICY = {
    "quotaMode": "per-day",
    "dailyQuota": {"T2": 240, "T3": 240, "T4": 240, "T5": 240, "T6": 240, "T7": 300, "CN": 300},
    "reminderMinutes": 10,
    "schedules": [{"id": "sch-sleep", "name": "Giờ ngủ", "kind": "lock", "from": "21:00", "to": "07:00", "days": ["T2", "T3", "T4", "T5", "CN"]}],
    "apps": [
        {"id": "app-game-a", "name": "Trò chơi A", "group": "Trò chơi", "rule": "limit", "limitMinutes": 60},
        {"id": "app-learn", "name": "Học trực tuyến", "group": "Học tập", "rule": "allow"},
        {"id": "app-video", "name": "Trình phát video", "group": "Giải trí", "rule": "allow"},
    ],
    "domainMode": "blocklist",
    "domains": ["game-online.example"],
    "categoryRules": dict(DEFAULT_RULES),
    "allowDomains": [],
    "notifyNewApps": True,
}

#: (loại, tên, số phút mỗi ngày: cộng thêm theo thứ tự ngày để số liệu không đều nhau)
SAMPLE_USAGE = [
    ("app_stop", "app-game-a", 30),
    ("app_stop", "app-learn", 45),
    ("app_stop", "app-video", 25),
    ("domain_query", "hoctructuyen.example", 40),
    ("domain_query", "tintuc.example", 15),
    ("domain_query", "video.example", 20),
]


def check_allowed(settings: Settings) -> None:
    if not settings.dev_mode:
        raise RuntimeError(
            "Từ chối tạo dữ liệu mẫu: chưa bật OGK_DEV_MODE. Tài khoản demo có mật khẩu công khai không được nằm trên máy chủ thật."
        )


def seed_database(engine: Engine, clock: Clock) -> bool:
    """Tạo dữ liệu mẫu. Trả False (không làm gì) nếu tài khoản demo đã có."""
    init_db(engine)
    with Session(engine) as db:
        if db.scalars(select(Account).where(Account.username == DEMO_USERNAME)).first():
            return False
        account = Account(
            phone=DEMO_PHONE,
            username=DEMO_USERNAME,
            password_hash=hash_password(DEMO_PASSWORD),
            display_name=DEMO_USERNAME,
            created_at=clock.db_now(),
        )
        db.add(account)
        db.flush()
        child = Child(account_id=account.id, name="Bé An", birth_year=clock.today().year - 10, created_at=clock.db_now())
        db.add(child)
        db.flush()
        policy_service.ensure(db, child).data = copy.deepcopy(SAMPLE_POLICY)

        days = days_back(clock.today(), 7)
        for i, day in enumerate(days):
            at = clock.db_now() - timedelta(days=len(days) - 1 - i)
            for kind, name, base in SAMPLE_USAGE:
                db.add(
                    UsageEvent(
                        device_id=None,
                        child_id=child.id,
                        client_event_id=f"seed-{day.isoformat()}-{name}",
                        ts=at,
                        local_date=day,
                        type=kind,
                        subject=name,
                        duration_sec=(base + (i * 3) % 11) * 60,
                    )
                )
        db.commit()
    return True


def main() -> None:
    settings = Settings()
    try:
        check_allowed(settings)
    except RuntimeError as problem:
        raise SystemExit(str(problem)) from None
    engine = make_engine(settings.database_url)
    if seed_database(engine, Clock(settings.timezone)):
        print(f"Đã tạo tài khoản demo: {DEMO_USERNAME} / {DEMO_PASSWORD} (trẻ: Bé An, 7 ngày số liệu).")
    else:
        print(f"Tài khoản {DEMO_USERNAME} đã có, không tạo thêm.")


if __name__ == "__main__":
    main()
