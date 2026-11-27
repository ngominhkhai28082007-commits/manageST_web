"""Các bảng của cơ sở dữ liệu. Ba nhóm chính như trong kiến trúc: policy, event (sử dụng), audit."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base
from .field_crypto import Encrypted


def new_id(prefix: str) -> str:
    """Id ngắn, đọc được trong log: "dev_3f9a1c2b7d4e"."""
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("acc"))
    #: Trường nhạy cảm mã hóa AES-GCM khi lưu (đề F5.5, `field_crypto.py`). Số điện thoại và email tra cứu lúc đăng nhập nên mã hóa tất định.
    phone: Mapped[str | None] = mapped_column(Encrypted("accounts.phone", lookup=True), unique=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    #: Tài khoản tạo bằng Google không có mật khẩu riêng.
    password_hash: Mapped[str | None] = mapped_column(String(255))
    google_email: Mapped[str | None] = mapped_column(Encrypted("accounts.google_email", lookup=True), unique=True)
    display_name: Mapped[str] = mapped_column(Encrypted("accounts.display_name"))
    #: Tăng mỗi khi đổi mật khẩu: token cũ mang số cũ nên bị coi là hết hạn (đăng xuất mọi phiên cũ).
    token_epoch: Mapped[int] = mapped_column(Integer, default=0)
    #: Vai trò (đề F5.6): "parent" hoặc "admin". Máy của trẻ là vai trò "child-view" (token thiết bị), không phải tài khoản.
    role: Mapped[str] = mapped_column(String(16), default="parent")
    #: Xác thực hai bước (TOTP, đề F5.1 điểm cộng, `totp.py`). Khóa bí mật mã hóa AES-GCM như các trường nhạy cảm khác.
    #: `totp_pending`: khóa vừa tạo, chờ phụ huynh nhập đúng một mã mới bật. `totp_last_step`: bước thời gian của mã dùng lần trước (chống dùng lại).
    totp_secret: Mapped[str | None] = mapped_column(Encrypted("accounts.totp_secret"))
    totp_pending: Mapped[str | None] = mapped_column(Encrypted("accounts.totp_pending"))
    totp_last_step: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime)

    children: Mapped[list[Child]] = relationship(back_populates="account", cascade="all, delete-orphan")
    backup_codes: Mapped[list[BackupCode]] = relationship(back_populates="account", cascade="all, delete-orphan")


class BackupCode(Base):
    """Mã dự phòng của xác thực hai bước (`backup_codes.py`): chỉ lưu bản băm, mỗi mã dùng một lần."""

    __tablename__ = "backup_codes"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("bkc"))
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime)
    used_at: Mapped[datetime | None] = mapped_column(DateTime)

    account: Mapped[Account] = relationship(back_populates="backup_codes")


class ParentSession(Base):
    """Một phiên đăng nhập của phụ huynh (đề F5.2, `sessions.py`). Chỉ lưu bản băm của mã phiên và mã CSRF."""

    __tablename__ = "parent_sessions"

    id_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    #: `token_epoch` của tài khoản lúc đăng nhập: đổi mật khẩu thì epoch tăng, phiên cũ tự mất hiệu lực.
    epoch: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class OtpCode(Base):
    """Mã xác minh quên mật khẩu. Chỉ lưu bản băm, và khóa sau vài lần nhập sai."""

    __tablename__ = "otp_codes"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("otp"))
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"))
    code_hash: Mapped[str] = mapped_column(String(255))
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used: Mapped[bool] = mapped_column(default=False)


class Child(Base):
    __tablename__ = "children"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("chd"))
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(Encrypted("children.name"))
    birth_year: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime)

    account: Mapped[Account] = relationship(back_populates="children")
    devices: Mapped[list[Device]] = relationship(back_populates="child", cascade="all, delete-orphan")


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("dev"))
    child_id: Mapped[str] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(Encrypted("devices.name"))  # thường có tên trẻ ("Máy của An")
    os: Mapped[str] = mapped_column(String(20))
    #: pending (chờ ghép nối) | online | offline | uninstalled (trẻ gỡ app) | revoked (đã thu hồi đồng thuận)
    status: Mapped[str] = mapped_column(String(16), default="pending")
    last_seen: Mapped[datetime | None] = mapped_column(DateTime)
    #: Chỉ lưu bản băm của token thiết bị; token thật chỉ trả về đúng một lần lúc trẻ đồng ý.
    token_hash: Mapped[str | None] = mapped_column(String(128), index=True)
    #: SHA-256 của mã máy (agent băm MachineGuid trên máy trẻ), gửi lúc nhập mã. Không ai xem; chỉ để kiểm token làm mới.
    fingerprint: Mapped[str | None] = mapped_column(String(64))
    parent_consent_at: Mapped[datetime | None] = mapped_column(DateTime)
    child_consent_at: Mapped[datetime | None] = mapped_column(DateTime)
    consent_policy_version: Mapped[str | None] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime)
    #: Phụ huynh đã bấm "Khóa ngay" và máy đã áp dụng; hết khi máy áp dụng lệnh "Mở khóa" (đề F4.2, mục 4.3).
    parent_locked: Mapped[bool] = mapped_column(Boolean, default=False)
    #: "Tạm nghỉ của phụ huynh" (đề F4, điểm cộng): tới lúc này máy không tính giới hạn thời gian. Đặt khi máy áp dụng lệnh "pause".
    paused_until: Mapped[datetime | None] = mapped_column(DateTime)

    child: Mapped[Child] = relationship(back_populates="devices")
    pairing: Mapped[Pairing | None] = relationship(back_populates="device", cascade="all, delete-orphan", uselist=False)


class Pairing(Base):
    __tablename__ = "pairings"

    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), primary_key=True)
    #: Mã 6 số. Để nguyên văn vì phụ huynh cần xem lại ("Xem mã ghép nối"); sống ngắn và khóa khi nhập sai nhiều lần.
    code: Mapped[str] = mapped_column(String(8), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    #: waiting | code-entered | child-agreed | child-declined
    state: Mapped[str] = mapped_column(String(16), default="waiting")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    claim_token_hash: Mapped[str | None] = mapped_column(String(128))

    device: Mapped[Device] = relationship(back_populates="pairing")


class Policy(Base):
    """Chính sách của một trẻ. `data` là JSON cùng hình dạng với kiểu Policy ở giao diện."""

    __tablename__ = "policies"

    child_id: Mapped[str] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)
    #: Tăng mỗi lần lưu. Agent hỏi "bản nào" bằng số này để biết có cần tải lại không.
    version: Mapped[int] = mapped_column(Integer, default=1)
    #: Số phút phụ huynh cho thêm trong `bonus_date` (đã được máy trẻ áp dụng). Sang ngày mới thì mất.
    bonus_minutes: Mapped[int] = mapped_column(Integer, default=0)
    bonus_date: Mapped[date | None] = mapped_column(Date)


class UsageEvent(Base):
    """Một sự kiện theo lược đồ của đề F3.1: ts, device_id, child_id, type, subject, duration_sec, policy_id.
    Thêm đúng hai cột kỹ thuật: client_event_id (chống đếm trùng khi gửi lại) và local_date (gom theo ngày của gia đình)."""

    __tablename__ = "usage_events"
    __table_args__ = (
        UniqueConstraint("device_id", "client_event_id", name="uq_usage_dedupe"),
        Index("ix_usage_child_date", "child_id", "local_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #: Gỡ máy khỏi danh sách không được làm mất dữ liệu sử dụng của trẻ: chỉ bỏ liên kết tới máy (SET NULL).
    device_id: Mapped[str | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    child_id: Mapped[str] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"))
    #: Agent tự đặt id cho mỗi sự kiện; gửi lại (mất mạng, thử lại) thì server nhận ra và bỏ qua, không đếm trùng.
    client_event_id: Mapped[str] = mapped_column(String(64))
    ts: Mapped[datetime] = mapped_column(DateTime)
    local_date: Mapped[date] = mapped_column(Date)
    #: Một trong 9 loại của đề (`event_types.EVENT_TYPES`).
    type: Mapped[str] = mapped_column(String(20))
    #: Mã ứng dụng hoặc tên miền cấp hai. Không lưu nội dung gì khác (dữ liệu tối thiểu).
    subject: Mapped[str] = mapped_column(String(255))
    duration_sec: Mapped[int] = mapped_column(Integer, default=0)
    #: Bản chính sách đang áp dụng trên máy lúc xảy ra sự kiện (sự kiện cũ, trước khi có trường này, thì để trống).
    policy_id: Mapped[int | None] = mapped_column(Integer)


class Request(Base):
    """Yêu cầu của trẻ gửi lên phụ huynh: xin giờ, xin mở ứng dụng, xin mở trang web, hoặc thu hồi đồng thuận."""

    __tablename__ = "requests"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("req"))
    child_id: Mapped[str] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), index=True)
    #: Lịch sử yêu cầu vẫn còn sau khi gỡ máy (SET NULL).
    device_id: Mapped[str | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"), index=True)
    kind: Mapped[str] = mapped_column(String(8))  # time | app | site | revoke
    created_at: Mapped[datetime] = mapped_column(DateTime)
    minutes: Mapped[int | None] = mapped_column(Integer)
    app_id: Mapped[str | None] = mapped_column(String(64))
    domain: Mapped[str | None] = mapped_column(String(255))
    reason: Mapped[str | None] = mapped_column(String(200))
    note: Mapped[str | None] = mapped_column(String(200))
    #: pending | approved | rejected | cancelled | confirmed (chỉ dùng cho thu hồi)
    status: Mapped[str] = mapped_column(String(10), default="pending")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime)
    granted_minutes: Mapped[int | None] = mapped_column(Integer)
    parent_message: Mapped[str | None] = mapped_column(String(200))
    command_id: Mapped[str | None] = mapped_column(String(32))


class Mission(Base):
    """Nhiệm vụ phụ huynh giao, làm xong được thưởng giờ (đề F1, điểm cộng; `routers/missions.py`)."""

    __tablename__ = "missions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("mis"))
    child_id: Mapped[str] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(Encrypted("missions.title"))
    #: Số phút thưởng khi phụ huynh duyệt.
    minutes: Mapped[int] = mapped_column(Integer)
    #: open | done | approved | cancelled
    status: Mapped[str] = mapped_column(String(10), default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime)
    done_at: Mapped[datetime | None] = mapped_column(DateTime)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime)
    command_id: Mapped[str | None] = mapped_column(String(32))


class Command(Base):
    """Lệnh từ phụ huynh xuống máy trẻ: sent -> received -> applied. Máy ngoại tuyến thì lệnh nằm chờ."""

    __tablename__ = "commands"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("cmd"))
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    #: grant-time | open-app | open-site | delete-data | policy | revoke | lock-now | unlock | pause | resume
    kind: Mapped[str] = mapped_column(String(16))
    state: Mapped[str] = mapped_column(String(10), default="sent")  # sent | received | applied | failed | cancelled
    created_at: Mapped[datetime] = mapped_column(DateTime)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime)
    request_id: Mapped[str | None] = mapped_column(String(32))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)


class AuditEntry(Base):
    """Nhật ký "ai đã làm gì". Ghi cả việc phụ huynh XEM dữ liệu của trẻ, để trẻ thấy được (Quy định 4)."""

    __tablename__ = "audit"
    __table_args__ = (Index("ix_audit_child_at", "child_id", "at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    at: Mapped[datetime] = mapped_column(DateTime)
    actor: Mapped[str] = mapped_column(String(8))  # parent | child | system
    child_id: Mapped[str | None] = mapped_column(String(32), index=True)
    action: Mapped[str] = mapped_column(String(100))
    detail: Mapped[str] = mapped_column(Text, default="—")
    #: Địa chỉ IP của phụ huynh lúc làm việc đó (đề F4.4). Chỉ ghi cho việc của phụ huynh, không ghi IP của máy trẻ;
    #: chỉ phụ huynh thấy, Màn hình minh bạch của trẻ không có trường này.
    ip: Mapped[str | None] = mapped_column(String(45))


class Deletion(Base):
    """Một lần "Xóa toàn bộ dữ liệu": máy chủ xóa ngay, máy trẻ xóa khi nhận lệnh."""

    __tablename__ = "deletions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("del"))
    child_id: Mapped[str] = mapped_column(String(32), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime)
    server_done_at: Mapped[datetime] = mapped_column(DateTime)
    command_id: Mapped[str | None] = mapped_column(String(32))
