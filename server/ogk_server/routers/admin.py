"""Vai trò quản trị tối thiểu (đề F5.6): xem danh sách tài khoản để vận hành máy chủ, **không** xem dữ liệu của trẻ.

Ba vai trò của đề: `parent` và `admin` là cột `role` của tài khoản phụ huynh; `child-view` là máy của trẻ (token thiết bị, chỉ đọc được
Màn hình minh bạch của chính trẻ đó). Admin chỉ thấy tên đăng nhập, ngày tạo và **số lượng** trẻ, máy: không tên trẻ, không số phút,
không nhật ký. Các API của phụ huynh vẫn kiểm quyền sở hữu, nên admin cũng không mở được trẻ của gia đình khác.

Cấp quyền admin chỉ bằng dòng lệnh trên chính máy chủ (`python -m ogk_server.routers.admin <tên đăng nhập>`), không có API nào tự
nâng quyền."""

from __future__ import annotations

import sys

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..clock import to_iso
from ..deps import current_account, get_db
from ..models import Account, Child, Device

router = APIRouter(prefix="/admin", tags=["admin"])

ROLES = ("parent", "admin")


def require_admin(account: Account = Depends(current_account)) -> Account:
    if account.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ quản trị viên mới xem được mục này.")
    return account


@router.get("/accounts")
def list_accounts(_admin: Account = Depends(require_admin), db: Session = Depends(get_db)) -> list[dict]:
    children = dict(db.execute(select(Child.account_id, func.count(Child.id)).group_by(Child.account_id)).all())
    devices = dict(db.execute(select(Child.account_id, func.count(Device.id)).join(Device, Device.child_id == Child.id).group_by(Child.account_id)).all())
    rows = db.scalars(select(Account).order_by(Account.created_at)).all()
    return [
        {"id": a.id, "username": a.username, "role": a.role, "createdAt": to_iso(a.created_at), "children": children.get(a.id, 0), "devices": devices.get(a.id, 0)}
        for a in rows
    ]


def main(argv: list[str] | None = None) -> int:
    """Cấp hoặc bỏ quyền admin: `python -m ogk_server.routers.admin an.me` hoặc `... an.me --bo`."""
    from ..config import Settings
    from ..db import init_db, make_engine, make_session_factory

    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("Cách dùng: python -m ogk_server.routers.admin <tên đăng nhập> [--bo]")
        return 2
    engine = make_engine(Settings().database_url)
    init_db(engine)
    with make_session_factory(engine)() as db:
        account = db.scalars(select(Account).where(func.lower(Account.username) == args[0].lower())).first()
        if account is None:
            print(f"Không có tài khoản {args[0]}.")
            return 1
        account.role = "parent" if "--bo" in args else "admin"
        db.commit()
        print(f"{account.username}: vai trò {account.role}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
