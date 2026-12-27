"""Hình dạng dữ liệu vào/ra của API. JSON dùng camelCase để khớp với các kiểu dữ liệu của giao diện web (types.ts)."""

from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


# ---- kiểu nhỏ dùng lại -------------------------------------------------------------

DayKey = Literal["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
DAY_KEYS: tuple[str, ...] = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")
HHMM = Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
Text200 = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Minutes = Annotated[int, Field(ge=1, le=240)]
#: Độ dài tối thiểu khi ĐẶT mật khẩu (đăng ký, đặt lại). Đăng nhập không kiểm độ dài, nên mật khẩu đã đặt từ trước vẫn đăng nhập được.
MIN_PASSWORD_LENGTH = 10

_DOMAIN = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$")


#: 6 nhóm tên miền (đề F2.4), theo cột `nhom` của bảng phân loại.
CATEGORIES: tuple[str, ...] = ("giao_duc", "giai_tri", "mang_xa_hoi", "tro_choi", "khong_phu_hop_lua_tuoi", "chua_phan_loai")
Category = Literal["giao_duc", "giai_tri", "mang_xa_hoi", "tro_choi", "khong_phu_hop_lua_tuoi", "chua_phan_loai"]


def normalize_domain(value: str) -> str:
    """"https://Game.Example:8080/abc?x=1" -> "game.example"."""
    v = value.strip().lower()
    v = re.sub(r"^[a-z][a-z0-9+.-]*://", "", v)
    v = re.split(r"[/?#]", v, maxsplit=1)[0]
    v = re.sub(r":\d+$", "", v)
    return v.rstrip(".")


def validate_domain(value: str) -> str:
    domain = normalize_domain(value)
    if not _DOMAIN.match(domain):
        raise ValueError("Tên miền không hợp lệ.")
    return domain


#: Số quy tắc đường dẫn tối đa và độ dài mỗi quy tắc (proxy HTTP cục bộ, đề F2 điểm cộng).
MAX_PATH_RULES = 50
MAX_PATH_RULE_LENGTH = 200


def validate_path_rule(value: str) -> str:
    """"https://www.YouTube.com/shorts" -> "www.youtube.com/shorts": tên miền chữ thường, đường dẫn giữ nguyên chữ hoa thường, bỏ ? và #."""
    text = value.strip()
    for scheme in ("http://", "https://"):
        if text.lower().startswith(scheme):
            text = text[len(scheme):]
    host, slash, path = text.partition("/")
    path = ("/" + path).split("?")[0].split("#")[0].rstrip("/") if slash else ""
    if not path:
        raise ValueError("Quy tắc đường dẫn cần có phần sau tên miền, ví dụ youtube.com/shorts. Muốn chặn cả trang thì thêm vào danh sách tên miền.")
    rule = validate_domain(host) + path
    if len(rule) > MAX_PATH_RULE_LENGTH:
        raise ValueError(f"Quy tắc đường dẫn tối đa {MAX_PATH_RULE_LENGTH} ký tự.")
    return rule


# ---- tài khoản ----------------------------------------------------------------------


class RegisterIn(ApiModel):
    phone: str
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
    password: Annotated[str, Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)]

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v)
        if not re.fullmatch(r"0\d{9}", digits):
            raise ValueError("Số điện thoại không hợp lệ.")
        return digits

    @field_validator("username")
    @classmethod
    def _username(cls, v: str) -> str:
        if len(v) < 3:
            raise ValueError("Tên đăng nhập cần ít nhất 3 ký tự.")
        if not re.fullmatch(r"[A-Za-z0-9._-]+", v):
            raise ValueError("Chỉ dùng chữ không dấu, số, dấu chấm, gạch ngang và gạch dưới.")
        if not re.search(r"[A-Za-z]", v):
            raise ValueError("Tên đăng nhập cần có ít nhất một chữ cái.")
        return v


class LoginIn(ApiModel):
    id: str  # số điện thoại, tên đăng nhập hoặc email Google
    password: str
    #: Mã 6 số của ứng dụng xác thực, chỉ cần khi tài khoản đã bật xác thực hai bước.
    totp_code: str | None = None


class GoogleIn(ApiModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=255)]
    #: False: chỉ đăng nhập nếu đã có tài khoản. True: tạo tài khoản mới nếu chưa có.
    create: bool = False
    totp_code: str | None = None

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", v):
            raise ValueError("Email không hợp lệ.")
        return v


class ForgotIn(ApiModel):
    id: str


class VerifyOtpIn(ApiModel):
    id: str
    code: Annotated[str, StringConstraints(pattern=r"^\d{6}$")]


class ResetPasswordIn(ApiModel):
    reset_token: str
    password: Annotated[str, Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)]


class AccountOut(ApiModel):
    id: str
    username: str
    display_name: str
    phone: str | None
    google_email: str | None
    totp_enabled: bool = False
    #: Số mã dự phòng còn dùng được (0 khi chưa bật xác thực hai bước).
    backup_codes_left: int = 0
    #: Tài khoản tạo bằng Google không có mật khẩu riêng (web dùng để biết xác nhận việc nguy hiểm bằng cách nào).
    has_password: bool = True


class TotpEnabledOut(AccountOut):
    #: Bộ mã dự phòng mới, chỉ hiện đúng một lần: máy chủ chỉ giữ bản băm.
    backup_codes: list[str]


class DeleteAccountIn(ApiModel):
    #: Xác nhận bằng mật khẩu. Tài khoản tạo bằng Google không có mật khẩu: gõ lại đúng tên đăng nhập (email).
    password: str | None = None
    confirm_name: str | None = None
    totp_code: str | None = None


class ParentUninstallIn(ApiModel):
    """Phụ huynh gõ ngay trên máy trẻ (đề F4.5). Chỉ dùng để kiểm một lần, không lưu ở đâu."""

    password: str
    totp_code: str | None = None


class TotpSetupOut(ApiModel):
    #: Khóa bí mật (base32) để gõ tay vào ứng dụng xác thực, và đường dẫn otpauth:// cho ứng dụng tự điền.
    secret: str
    uri: str


class TotpCodeIn(ApiModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, max_length=12)]


class MissionIn(ApiModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    #: Phút thưởng: 5 tới 120, giống ô "cho thêm giờ".
    minutes: Annotated[int, Field(ge=5, le=120)]


class MissionOut(ApiModel):
    id: str
    child_id: str
    title: str
    minutes: int
    status: str
    created_at: str
    done_at: str | None = None
    decided_at: str | None = None


class TokenOut(ApiModel):
    #: Mã phiên (cũng nằm trong cookie HttpOnly `ogk_session`). Web không lưu mã này; công cụ và test gửi nó bằng Bearer.
    token: str
    #: Mã chống CSRF (cũng nằm trong cookie `ogk_csrf`): web gửi lại trong header X-CSRF-Token khi ghi.
    csrf_token: str
    account: AccountOut
    #: True khi vừa tạo tài khoản mới (giao diện đưa người dùng sang bước Thêm thiết bị).
    created: bool = False


# ---- trẻ và thiết bị ----------------------------------------------------------------


class ChildIn(ApiModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    birth_year: Annotated[int, Field(ge=2000, le=2100)]


class ChildOut(ApiModel):
    id: str
    name: str
    birth_year: int


class DeviceOut(ApiModel):
    id: str
    child_id: str
    name: str
    os: str
    status: str
    last_seen: str | None
    parent_consent_at: str | None
    child_consent_at: str | None
    parent_locked: bool = False
    paused_until: str | None = None


# ---- ghép nối -----------------------------------------------------------------------


class EnrollStartIn(ApiModel):
    #: Có child_id thì thêm máy cho trẻ đã có; không thì tạo trẻ mới từ child_name và birth_year.
    child_id: str | None = None
    child_name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    birth_year: Annotated[int, Field(ge=2000, le=2100)] | None = None
    device_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    os: Literal["Windows 10", "Windows 11"]
    #: Phụ huynh phải xác nhận đã đọc chính sách trước khi mã được tạo.
    parent_agrees: bool

    @model_validator(mode="after")
    def _child(self) -> EnrollStartIn:
        if not self.child_id and not (self.child_name and self.birth_year):
            raise ValueError("Cần child_id, hoặc cả child_name và birth_year.")
        return self


class PairingOut(ApiModel):
    device_id: str
    child_id: str
    code: str
    expires_at: str
    state: str


class ClaimIn(ApiModel):
    """Mã ghép nối 8 ký tự (được gõ kèm khoảng trắng hay gạch, chữ thường), và dấu vân tay của máy (đề mục 4.3 P1)."""

    code: Annotated[str, StringConstraints(min_length=1, max_length=20)]
    #: SHA-256 (hex) của mã máy, băm ngay trên máy trẻ: không lộ mã máy thật. Tab máy trẻ trên web gửi một số ngẫu nhiên.
    device_fingerprint: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")] | None = None

    @field_validator("code")
    @classmethod
    def _normalize_code(cls, value: str) -> str:
        from .security import PAIRING_ALPHABET, PAIRING_LENGTH, normalize_pairing_code

        code = normalize_pairing_code(value)
        if len(code) != PAIRING_LENGTH or any(ch not in PAIRING_ALPHABET for ch in code):
            raise ValueError("Mã gồm 8 ký tự (chữ in hoa và số). Kiểm tra lại mã bố mẹ đọc.")
        return code


class ClaimOut(ApiModel):
    """Những gì trẻ cần đọc trước khi quyết định (màn đồng thuận trên máy trẻ)."""

    claim_token: str
    device_name: str
    child_name: str
    policy_version: str
    collected: list[str]
    not_collected: list[str]


class ConsentIn(ApiModel):
    claim_token: str
    agree: bool


class ConsentOut(ApiModel):
    agreed: bool
    device_id: str | None = None
    #: Chỉ có khi trẻ đồng ý. Token làm mới chỉ trả MỘT lần: agent phải lưu lại ngay (đề mục 4.3 P1: cặp token).
    refresh_token: str | None = None
    access_token: str | None = None
    #: Số giây token truy cập còn dùng được.
    expires_in: int | None = None


class RefreshIn(ApiModel):
    refresh_token: Annotated[str, StringConstraints(min_length=1, max_length=200)]
    #: Máy ghép nối có dấu vân tay thì phải gửi đúng dấu đó: token chép sang máy khác không dùng được.
    device_fingerprint: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")] | None = None


class AccessOut(ApiModel):
    access_token: str
    expires_in: int


# ---- chính sách ---------------------------------------------------------------------


class ScheduleIn(ApiModel):
    id: Annotated[str, StringConstraints(min_length=1, max_length=40)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    kind: Literal["lock", "block-games"]
    from_: HHMM = Field(alias="from")
    to: HHMM
    days: Annotated[list[DayKey], Field(min_length=1)]

    @model_validator(mode="after")
    def _differ(self) -> ScheduleIn:
        if self.from_ == self.to:
            raise ValueError("Giờ bắt đầu và giờ kết thúc không được giống nhau.")
        return self


#: SHA-256 của tệp chương trình, viết thường (đề F2.1).
Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
#: Ứng dụng tự cập nhật thì mã băm đổi: giữ chừng này mã gần nhất cho mỗi ứng dụng.
MAX_APP_HASHES = 10


AppGroup = Literal["Trò chơi", "Công cụ", "Học tập", "Giải trí", "Liên lạc", "Sáng tạo", "Chưa phân loại"]


class AppEntryIn(ApiModel):
    id: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    group: AppGroup
    rule: Literal["allow", "limit", "block"]
    limit_minutes: Annotated[int, Field(ge=1, le=1440)] | None = None
    blocked_by: str | None = None
    is_new: bool | None = None
    #: Dấu vân tay các bản tệp chương trình đã gặp. Máy chủ tự học từ agent; phụ huynh gửi gì lên cũng bị bỏ qua (xem put_policy).
    sha256: Annotated[list[Sha256], Field(max_length=MAX_APP_HASHES)] | None = None

    @model_validator(mode="after")
    def _limit(self) -> AppEntryIn:
        if self.rule == "limit" and self.limit_minutes is None:
            raise ValueError("Quy tắc giới hạn cần có số phút.")
        return self


class PolicyIn(ApiModel):
    quota_mode: Literal["same", "per-day"]
    daily_quota: dict[DayKey, Annotated[int, Field(ge=0, le=1440)]]
    reminder_minutes: Annotated[int, Field(ge=0, le=120)]
    schedules: list[ScheduleIn]
    apps: list[AppEntryIn]
    domain_mode: Literal["blocklist", "allowlist"]
    domains: list[str]
    #: Nhóm nào cho phép, nhóm nào chặn (đề F2.4). Chỉ áp dụng ở chế độ "chặn danh sách".
    category_rules: dict[Category, Literal["allow", "block"]]
    #: Ngoại lệ: luôn cho phép dù nhóm của nó bị chặn (vd trang web phụ huynh vừa duyệt cho mở).
    allow_domains: list[str]
    notify_new_apps: bool
    #: Ngân sách riêng của một nhóm ứng dụng trong ngày (đề F1.6, vd trò chơi 45 phút): bộ đếm độc lập với quota chung.
    group_budgets: dict[AppGroup, Annotated[int, Field(ge=0, le=1440)]] = {}
    #: Nhóm không tính vào quota chung và vẫn dùng được khi đã hết giờ (vd học tập). Giờ khóa máy và "Khóa ngay" vẫn áp dụng.
    quota_free_groups: list[AppGroup] = []
    #: Chặn theo đường dẫn ở proxy HTTP cục bộ của agent (đề F2, điểm cộng), dạng "tên-miền/đường-dẫn". Chỉ xem được đường dẫn của
    #: trang http://; trang https:// được mã hóa nên chỉ chặn được theo tên miền (agent không giải mã HTTPS, xem http_proxy.py).
    blocked_paths: Annotated[list[str], Field(max_length=MAX_PATH_RULES)] = []

    @field_validator("blocked_paths")
    @classmethod
    def _paths(cls, v: list[str]) -> list[str]:
        out: list[str] = []
        for item in v:
            rule = validate_path_rule(item)
            if rule not in out:
                out.append(rule)
        return out

    @field_validator("daily_quota")
    @classmethod
    def _all_days(cls, v: dict[str, int]) -> dict[str, int]:
        if set(v) != set(DAY_KEYS):
            raise ValueError("Cần quota đủ 7 ngày T2..CN.")
        return v

    @field_validator("category_rules")
    @classmethod
    def _all_categories(cls, v: dict[str, str]) -> dict[str, str]:
        if set(v) != set(CATEGORIES):
            raise ValueError("Cần quy tắc cho đủ 6 nhóm tên miền.")
        return {c: v[c] for c in CATEGORIES}

    @field_validator("domains", "allow_domains")
    @classmethod
    def _domains(cls, v: list[str]) -> list[str]:
        out: list[str] = []
        for item in v:
            domain = validate_domain(item)
            if domain not in out:
                out.append(domain)
        return out

    @model_validator(mode="after")
    def _consistency(self) -> PolicyIn:
        if self.quota_mode == "same" and len(set(self.daily_quota.values())) > 1:
            raise ValueError('Kiểu "giống nhau mọi ngày" thì quota bảy ngày phải bằng nhau.')
        ids = [s.id for s in self.schedules]
        if len(set(ids)) != len(ids):
            raise ValueError("Mã khung giờ bị trùng.")
        schedule_ids = set(ids)
        app_ids = [a.id for a in self.apps]
        if len(set(app_ids)) != len(app_ids):
            raise ValueError("Mã ứng dụng bị trùng.")
        biggest = max(self.daily_quota.values())
        for app in self.apps:
            if app.blocked_by and app.blocked_by not in schedule_ids:
                raise ValueError(f"Ứng dụng “{app.name}” gắn với khung giờ không tồn tại.")
            if app.rule == "limit" and app.limit_minutes is not None and app.limit_minutes > biggest:
                raise ValueError(f"Giới hạn của “{app.name}” không được vượt quota ngày.")
        return self


class BonusIn(ApiModel):
    minutes: Minutes


# ---- sự kiện từ agent ---------------------------------------------------------------


class UsageEventIn(ApiModel):
    """Sự kiện theo lược đồ của đề F3.1. Agent gửi `ts, type, subject, durationSec, policyId`; device_id và child_id lấy từ token."""

    client_event_id: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    #: Thời điểm xảy ra (ISO 8601). Quá cũ so với hạn lưu thì bị bỏ.
    ts: str
    type: Literal["app_start", "app_stop", "domain_query", "blocked_app", "blocked_domain", "quota_warning", "locked"]
    subject: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    duration_sec: Annotated[int, Field(ge=0, le=86400)] = 0
    policy_id: Annotated[int, Field(ge=0)] | None = None

    @model_validator(mode="after")
    def _duration_fits_the_type(self) -> UsageEventIn:
        if self.type == "app_stop" and self.duration_sec < 1:
            raise ValueError("Sự kiện app_stop phải có thời lượng.")
        if self.type not in ("app_stop", "domain_query") and self.duration_sec != 0:
            raise ValueError(f"Sự kiện {self.type} không mang thời lượng.")
        return self


#: Dạng cũ (agent trước bản 21/11/2026): kind app|domain|blocked_app|locked, name, minutes. Máy chủ đổi sang dạng mới khi nhận.
LEGACY_TYPE = {"app": "app_stop", "domain": "domain_query", "blocked_app": "blocked_app", "locked": "locked"}


class LegacyUsageEventIn(ApiModel):
    client_event_id: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    #: Thời điểm xảy ra (ISO 8601). Quá cũ so với hạn lưu thì bị bỏ.
    at: str
    #: app, domain: số phút dùng. blocked_app (mở ứng dụng bị chặn), locked (máy bị khóa): một lần bị chặn, `minutes` = 0 (đề F3.2).
    kind: Literal["app", "domain", "blocked_app", "locked"]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    minutes: Annotated[int, Field(ge=0, le=1440)]

    @model_validator(mode="after")
    def _minutes_fit_the_kind(self) -> LegacyUsageEventIn:
        counts = self.kind in ("blocked_app", "locked")
        if counts and self.minutes != 0:
            raise ValueError("Sự kiện bị chặn không mang số phút.")
        if not counts and self.minutes < 1:
            raise ValueError("Sự kiện dùng máy phải có ít nhất 1 phút.")
        return self

    def upgrade(self) -> UsageEventIn:
        return UsageEventIn(
            client_event_id=self.client_event_id, ts=self.at, type=LEGACY_TYPE[self.kind], subject=self.name, duration_sec=self.minutes * 60
        )


class EventsIn(ApiModel):
    events: Annotated[list[UsageEventIn | LegacyUsageEventIn], Field(max_length=500)]

    def upgraded(self) -> list[UsageEventIn]:
        return [e.upgrade() if isinstance(e, LegacyUsageEventIn) else e for e in self.events]


class EventsOut(ApiModel):
    accepted: int
    duplicates: int
    rejected: int


class ClockChangeIn(ApiModel):
    """Agent thấy giờ máy bị dời (F1.5). Chỉ có lúc nào và dời bao nhiêu giây: không có gì khác về máy hay về trẻ."""

    #: Lúc phát hiện, theo giờ thật của agent (ISO 8601).
    at: Annotated[str, StringConstraints(max_length=40)]
    #: Dương: giờ máy bị đẩy tới; âm: bị lùi. Tối đa 10 năm mỗi chiều.
    shift_seconds: Annotated[int, Field(ge=-315_360_000, le=315_360_000)]
    #: jump: agent thấy ngay lúc giờ máy nhảy. server: lệch so với giờ máy chủ (thường là đổi giờ lúc agent tắt).
    source: Literal["jump", "server"]


class AppHashIn(ApiModel):
    """Agent gặp một tệp chương trình có mã băm chưa có trong chính sách (đề F2.1)."""

    app: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
    sha256: Sha256


class HeartbeatIn(ApiModel):
    #: Bản chính sách agent đang giữ. Khác bản mới nhất thì phản hồi nhắc agent tải lại.
    policy_version: int = 0
    app_version: str | None = Field(default=None, max_length=32)
    clock_changes: Annotated[list[ClockChangeIn], Field(max_length=20)] = []
    app_hashes: Annotated[list[AppHashIn], Field(max_length=20)] = []


class CommandOut(ApiModel):
    id: str
    device_id: str
    kind: str
    state: str
    created_at: str
    applied_at: str | None
    request_id: str | None
    payload: dict


class HeartbeatOut(ApiModel):
    server_time: str
    latest_policy_version: int
    policy_stale: bool
    commands: list[CommandOut]
    #: Số giây trẻ đã dùng hôm nay trên các máy KHÁC đang được quản lý, theo ứng dụng. Agent cộng vào để quota
    #: là của trẻ chứ không phải của từng máy.
    others_today: dict[str, int] = {}


class AckIn(ApiModel):
    state: Literal["received", "applied", "failed"]


# ---- yêu cầu của trẻ ----------------------------------------------------------------


class RequestIn(ApiModel):
    kind: Literal["time", "app", "site", "revoke"]
    minutes: Minutes | None = None
    app_id: str | None = None
    domain: str | None = None
    reason: Text200 | None = None
    note: Text200 | None = None

    @model_validator(mode="after")
    def _by_kind(self) -> RequestIn:
        if self.kind == "time" and (self.minutes is None or not self.reason):
            raise ValueError("Xin thêm giờ cần có số phút và lý do.")
        if self.kind == "app" and (self.minutes is None or not self.app_id):
            raise ValueError("Xin mở ứng dụng cần có ứng dụng và số phút.")
        if self.kind == "site":
            if not self.domain:
                raise ValueError("Xin mở trang web cần có tên miền.")
            self.domain = validate_domain(self.domain)
        return self


class ApproveIn(ApiModel):
    #: Số phút phụ huynh chọn cho phép (có thể khác số trẻ xin). Bỏ qua với yêu cầu mở trang web.
    minutes: Minutes | None = None
    message: Text200 | None = None


class RejectIn(ApiModel):
    message: Text200 | None = None


class RequestOut(ApiModel):
    id: str
    child_id: str
    device_id: str
    kind: str
    created_at: str
    minutes: int | None
    app_id: str | None
    domain: str | None
    reason: str | None
    note: str | None
    status: str
    decided_at: str | None
    granted_minutes: int | None
    parent_message: str | None
    command_id: str | None


class Page[T](ApiModel):
    items: list[T]
    page: int
    page_size: int
    total: int


class AuditOut(ApiModel):
    id: int
    at: str
    actor: str
    child_id: str | None
    action: str
    detail: str


class ParentAuditOut(AuditOut):
    """Nhật ký đầy đủ cho phụ huynh: có thêm IP. Trẻ chỉ nhận `AuditOut` (không có IP)."""

    ip: str | None = None
