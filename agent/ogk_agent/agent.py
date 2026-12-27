"""Bộ não của agent: nhìn trẻ đang dùng máy thế nào, đếm giờ, đối chiếu chính sách, và giữ liên lạc với máy chủ.

Ba việc chạy song song: lấy mẫu (mỗi vài giây), đồng bộ (heartbeat mỗi 60 giây, hoặc ngay khi có "chuông"), và lắng nghe chuông.
Bất cứ lúc nào máy chủ báo máy đã ngừng được quản lý (403), mọi thứ dừng ngay và dữ liệu đã thu thập bị bỏ khỏi máy (Quy định 4)."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import Callable
from urllib.parse import urlsplit
from datetime import datetime, timedelta

from . import __version__
from .actions import Actions
from .aio import sleep_unless, wait_any
from .api import ApiError, Revoked, ServerClient, Unauthorized, Unreachable
from .chime import listen
from . import integrity
from .apphash import FileHasher
from . import safesearch
from .dns_proxy import Query
from .domain_filter import DomainFilter
from .clock import Clock, iso, parse_iso
from .commands import UnknownCommand, apply_command
from .config import AgentConfig
from .policy import EMPTY_POLICY, Decision, evaluate, quota_for, upcoming_lock
from .sensors import UNKNOWN_APP, Sample, Sensor
from .sensors.pushed import PushedSensor
from .store import LocalStore
from .tls import context_for
from .usage import UsageMeter
from .web_time import BROWSERS, SiteTracker

log = logging.getLogger("ogk_agent")

#: Một lần lấy mẫu tính tối đa bằng ngần này chu kỳ: máy ngủ đông hay treo vài giờ không bị tính là dùng vài giờ.
MAX_GAP_TICKS = 3
UPLOAD_BATCH = 500
MAX_BATCHES_PER_SYNC = 20
#: Câu báo cho trẻ khi chính sách đã "hết hạn" vì mất liên lạc quá lâu (đề mục 4.3: fail-open có báo).
EXPIRED_REASON = "Đã hơn {days} ngày không liên lạc được với máy chủ nên Giờ Xanh chỉ nhắc, không khóa máy. Nối mạng lại để bố mẹ cập nhật."
#: Lý do hiện cho trẻ khi bản chính sách trong sổ tay không khớp chữ ký (có người sửa tay tệp agent.db).
TAMPERED_REASON = "Chính sách trên máy đã bị sửa nên không dùng được. Giờ Xanh đang tải lại bản đúng từ máy chủ."
#: Giữa hai lần lấy mẫu, giờ máy đi khác đồng hồ đơn điệu quá ngần này giây nghĩa là giờ máy vừa bị đổi.
#: Nhiễu đo được trên máy thử chỉ 1,32 ms (p95), nên 5 giây không bắt nhầm. (Trên Windows đồng hồ đơn điệu
#: là GetTickCount64, vẫn chạy khi máy ngủ, nên ngủ dậy không bị tưởng là đổi giờ.)
CLOCK_JUMP_SECONDS = 5.0
#: Đối chiếu máy chủ thấy độ lệch khác lần trước quá ngần này giây thì ghi sự kiện (đổi giờ lúc agent tắt).
#: Dưới ngưỡng là đồng hồ trôi bình thường (máy thử chậm hơn NTP khoảng 1 giây): chỉnh lặng lẽ.
CLOCK_SKEW_SECONDS = 60.0
MAX_CLOCK_CHANGES = 20
#: Số mã băm tệp chương trình mới gửi kèm mỗi heartbeat (máy chủ nhận tối đa 20).
MAX_APP_HASHES_PER_SYNC = 20
#: Mỗi tên miền bị chặn chỉ ghi một sự kiện blocked_domain trong chừng này giây.
BLOCKED_NAME_SECONDS = 60.0
#: Nhắc nghỉ mắt 20-20-20 (đề F3.7): sau ngần này giây dùng máy liên tục, nhìn xa 6 mét trong 20 giây. Rời máy (rảnh tay quá 5 phút)
#: hay khóa máy là đã nghỉ: đếm lại từ đầu.
EYE_BREAK_SECONDS = 20 * 60
#: Tray hỏi agent 5 giây một lần. Quá ngần này giây không nghe thấy Tray thì coi như biểu tượng không hiện: agent tự dừng (F5.9).
TRAY_GRACE_SECONDS = 60.0


class Agent:
    def __init__(self, config: AgentConfig, store: LocalStore, client: ServerClient, sensor: Sensor, actions: Actions, clock: Clock) -> None:
        self.config = config
        self.store = store
        self.client = client
        self.sensor = sensor
        self.actions = actions
        self.clock = clock
        self.meter = UsageMeter(store, clock)
        #: Trang nào vừa được hỏi DNS (chỉ trong bộ nhớ), để chia thời gian dùng trình duyệt cho từng trang (D6).
        self.sites = SiteTracker()
        self.hasher = FileHasher()
        self.clock.offset = timedelta(seconds=store.clock_offset())
        #: Đồng hồ đơn điệu (chỉ đi tới, đổi giờ máy không ảnh hưởng). Test thay bằng đồng hồ giả.
        self.steady = time.monotonic
        #: Giờ thật và đồng hồ đơn điệu ở lần kiểm tra trước: mốc để phát hiện giờ máy bị đổi.
        self._clock_mark: tuple[datetime, float] | None = None
        #: Lần cuối Tray hỏi agent, và lúc agent bắt đầu chờ Tray (đồng hồ đơn điệu). `paused`: đang tự dừng vì không thấy Tray.
        self._tray_seen: float | None = None
        self._waiting_since: float | None = None
        self.paused = False
        #: Lúc xử lý mẫu trước (đồng hồ đơn điệu), để tính thời gian trôi qua giữa hai mẫu.
        self._last_tick: float | None = None
        #: Tên miền vừa bị chặn -> lúc ghi sự kiện (đồng hồ đơn điệu), để không ghi trùng.
        self._blocked_names: dict[str, float] = {}
        #: Ứng dụng ở lần lấy mẫu gần nhất, và lần đồng bộ gần nhất nói chuyện được với máy chủ: để Tray UI hiện cho trẻ xem.
        self.last_app: str | None = None
        self.last_sync_at: datetime | None = None
        #: Lần chặn ứng dụng gần nhất, để Tray hiện cửa sổ lý do (đề F2.2). `seq` tăng mỗi lần trẻ mở lại một ứng dụng bị chặn,
        #: nên Tray hiện cửa sổ đúng một lần cho mỗi lần chặn, không phải mỗi lần hỏi trạng thái.
        self.blocked_app: dict | None = None
        self._blocking: str | None = None
        #: Đang trong một đợt khóa cả máy: chỉ đếm một lần bị chặn cho mỗi đợt, không đếm mỗi lần khóa lại.
        self._device_blocked = False
        #: Nghỉ mắt 20-20-20: số giây dùng liên tục từ lần nghỉ trước, và số lần đã nhắc (Tray nhắc khi số này tăng).
        #: Chỉ nằm trong bộ nhớ, không lưu và không gửi đi.
        self._continuous_seconds = 0.0
        self.eye_breaks = 0
        #: Ứng dụng đã gửi app_start cho đợt dùng hiện tại; None khi trẻ rời máy hay máy khóa (lần sau là một lần bắt đầu mới).
        self._started: str | None = None
        #: Mốc cảnh báo đã gửi sự kiện quota_warning (lý do, mốc), để mỗi mốc chỉ gửi một lần.
        self._warning_mark: tuple | None = None

    # ---- đếm giờ và quyết định ----------------------------------------------------------------

    def record_sample(self, sample: Sample, elapsed: float) -> Decision | None:
        """Một lần lấy mẫu: tính giờ nếu trẻ đang thật sự dùng máy (không rảnh tay quá 5 phút, máy không khóa),
        rồi đối chiếu chính sách."""
        if self.store.state != "active":
            return None
        app = self.identify(sample)
        self.last_app = None if sample.locked else app
        if sample.locked or sample.idle_seconds >= self.config.idle_seconds:
            self._continuous_seconds = 0.0  # đã rời máy hoặc khóa máy: mắt được nghỉ
            self._started = None
        if not sample.locked and sample.idle_seconds < self.config.idle_seconds and elapsed > 0:
            seconds = min(elapsed, self.config.sample_seconds * MAX_GAP_TICKS)
            self.meter.record(app or UNKNOWN_APP, seconds)
            if (app or UNKNOWN_APP) != self._started:  # đề F3.1: app_start mỗi khi trẻ bắt đầu dùng một ứng dụng (đổi ứng dụng, hay quay lại sau khi rời máy)
                self._started = app or UNKNOWN_APP
                self._queue("app_start", self._started)
            self._continuous_seconds += seconds
            if self._continuous_seconds >= EYE_BREAK_SECONDS:
                self.eye_breaks += 1
                self._continuous_seconds = 0.0
            if app in BROWSERS:  # thời gian trên từng trang chỉ là phần của trình duyệt, nên tổng các trang không vượt nó
                for site, share in self.sites.split(seconds, self.steady()).items():
                    self.meter.record_site(site, share)
        decision = self.decide(app)
        self._note_blocked_app(decision, None if sample.locked else app)
        # Việc đóng ứng dụng tìm tiến trình theo tên tệp thật, nên truyền tên tệp, kèm cờ "ngụy trang" nếu mã băm nói khác.
        self.actions.apply(decision, sample.app, disguised=app != sample.app)
        return decision

    def identify(self, sample: Sample) -> str | None:
        """Ứng dụng này thật ra là ứng dụng nào (đề F2.1): trùng mã băm của một ứng dụng trong chính sách thì là ứng dụng đó, dù tệp tên gì.
        Mã băm chưa ai biết thì ghi lại để máy chủ học, và tạm nhận theo tên tệp."""
        if sample.locked or not sample.app or not sample.path:
            return sample.app
        digest = self.hasher.digest(sample.path)
        if digest is None:
            return sample.app
        policy, intact = self._policy()
        owner = next((a["id"] for a in (policy or {}).get("apps", []) if digest in a.get("sha256", ())), None) if intact else None
        if owner is None:
            self.store.add_app_hash(sample.app, digest)
        return owner or sample.app

    def _note_blocked_app(self, decision: Decision, app: str | None) -> None:
        """Mỗi lần bị chặn mới (mở một ứng dụng bị chặn, hay máy chuyển sang bị khóa) thành một sự kiện gửi lên cho dashboard (đề F3.2)."""
        blocking = app if decision.state == "block" and decision.scope == "app" else None
        if blocking is not None and blocking != self._blocking:
            seq = (self.blocked_app or {}).get("seq", 0) + 1
            names = {a["id"]: a.get("name") for a in (self.store.policy() or {}).get("apps", [])}
            self.blocked_app = {"seq": seq, "app": blocking, "name": names.get(blocking) or blocking, "reason": decision.reason}
            self._queue("blocked_app", blocking)
        self._blocking = blocking
        device_blocked = decision.state == "block" and decision.scope == "device"
        if device_blocked and not self._device_blocked:
            self._queue("locked", decision.cause or "quota")
        self._device_blocked = device_blocked
        # quota_warning (đề F3.1): mỗi mốc cảnh báo 10, 5, 1 phút hay lúc bắt đầu ân hạn, một sự kiện.
        mark = (decision.cause, decision.warning) if decision.state == "remind" and decision.warning is not None else None
        if mark is not None and mark != self._warning_mark:
            self._queue("quota_warning", decision.cause or "quota")
        self._warning_mark = mark

    def _queue(self, type_: str, subject: str) -> None:
        policy_id = self.store.policy_version() or None
        self.store.queue_event(type_, subject, iso(self.clock.now()), uuid.uuid4().hex, policy_id)

    # ---- chặn tên miền ở DNS proxy (lát 5, F2.3) -------------------------------------------------------

    def dns_filter(self) -> DomainFilter:
        """Bộ quyết định cho DnsProxy: theo chính sách đã kiểm chữ ký; không chặn khi đang tự dừng (F5.9), chính sách đã hết hạn
        (P5), chưa chạy --enforce, hay máy không còn được quản lý. Luôn cho qua tên máy chủ của Giờ Xanh để chế độ "chỉ cho phép"
        không cắt đường liên lạc của chính agent."""

        def policy() -> dict | None:
            if self.store.state != "active":
                return None
            current, intact = self._policy()
            return current if intact else None

        return DomainFilter(
            policy, always_allow=self._server_host, enforcing=self._dns_enforcing, on_block=self._note_blocked_domain, on_visit=self._note_visit
        )

    def _server_host(self) -> tuple[str, ...]:
        credentials = self.store.credentials()
        host = urlsplit(credentials.server_url).hostname if credentials else None
        return (host,) if host else ()

    def _dns_enforcing(self) -> bool:
        """DNS chỉ chặn (D2) và ép SafeSearch (D4) khi chặn thật (--enforce), agent không tự dừng, chính sách chưa hết hạn."""
        return (
            self.store.state == "active" and bool(getattr(self.actions, "enforcing", False)) and not self.paused and not self.policy_expired()
        )

    def dns_rewrite(self) -> Callable[[Query], str | None]:
        """SafeSearch (D4, đề F2.5): tên của công cụ tìm kiếm được trả lời bằng CNAME sang tên an toàn của chính nhà cung cấp."""

        def rewrite(query: Query) -> str | None:
            return safesearch.safe_name(query.name) if query.qclass == 1 and self._dns_enforcing() else None

        return rewrite

    def _note_blocked_domain(self, name: str) -> None:
        """Sự kiện blocked_domain (đề F3.1, F3.2). Trình duyệt hỏi A, AAAA, HTTPS liền nhau: mỗi tên chỉ ghi một lần trong 60 giây.
        Máy chủ tự rút tên về cấp hai."""
        now = self.steady()
        if self.paused or now - self._blocked_names.get(name, -BLOCKED_NAME_SECONDS) < BLOCKED_NAME_SECONDS:
            return
        self._blocked_names[name] = now
        self._queue("blocked_domain", name)

    def _note_visit(self, name: str) -> None:
        """Một trang vừa mở được (D6). Chỉ nhớ trong bộ nhớ; số giây được ghi lúc lấy mẫu, nếu trình duyệt đang ở trước nhất.
        Máy chủ của chính Giờ Xanh không phải trang trẻ vào."""
        if not self.paused:
            self.sites.seen(name, self.steady(), ignore=self._server_host())

    def _policy(self) -> tuple[dict | None, bool]:
        """Bản chính sách trong sổ tay, và nó có còn đúng như máy chủ đã ký không (đề F4.3).
        Chưa có khóa (máy cũ, chưa tải khóa lần nào) thì chưa kiểm được: tin tạm, và lần đồng bộ sau sẽ tải khóa."""
        policy = self.store.policy()
        key = self.store.policy_key()
        if policy is None or key is None or integrity.verify(key, policy, self.store.policy_signature()):
            return policy, True
        if self.store.policy_version() != 0:
            log.warning("Chính sách trong sổ tay không khớp chữ ký: không dùng, sẽ tải lại bản đúng từ máy chủ.")
            self.store.forget_policy_version()
        return policy, False

    def decide(self, app: str | None) -> Decision:
        policy, intact = self._policy()
        if not intact:
            # Không lùi về "chưa có chính sách" (sẽ là cho dùng thoải mái): sửa tay sổ tay không được là cách mở máy.
            return Decision("block", "device", TAMPERED_REASON, 0, cause="tampered")
        if policy is None:  # chưa tải được chính sách thì chưa chặn gì, trừ khi phụ huynh đã bấm "Khóa ngay"
            return evaluate(EMPTY_POLICY, now=self.clock.local(), used_minutes=0, used_by_app={}, bonus_minutes=0, app=None,
                            parent_locked=self.store.parent_locked())
        now = self.clock.now()
        decision = evaluate(
            policy,
            now=self.clock.local(now),
            used_minutes=self.meter.used_minutes(),
            used_by_app=self.meter.used_by_app_minutes(),
            bonus_minutes=self.store.bonus_for(self.clock.today().isoformat()),
            app=app,
            allowed_apps=self.store.allowed_apps(now),
            parent_locked=self.store.parent_locked(),
            paused_until=self._paused_until(now),
        )
        return self._soften_if_expired(decision, now)

    def _paused_until(self, now: datetime) -> datetime | None:
        """Lúc hết "tạm nghỉ của phụ huynh" theo giờ của gia đình, hoặc None nếu không đang tạm nghỉ."""
        until = self.store.paused_until()
        return self.clock.local(until) if until is not None and until > now else None

    def policy_expired(self, now: datetime | None = None) -> bool:
        """Đã quá `policy_grace_days` ngày không liên lạc được với máy chủ. Tính bằng giờ thật (F1.5), nên chỉnh đồng hồ
        tới vài ngày lúc agent đang chạy không làm chính sách hết hạn sớm."""
        last = self.store.last_contact()
        return last is not None and ((now or self.clock.now()) - last).total_seconds() > self.config.policy_grace_days * 86400

    def _soften_if_expired(self, decision: Decision, now: datetime) -> Decision:
        """Chính sách hết hạn: những gì đáng lẽ khóa chỉ còn là nhắc, và luôn báo cho trẻ vì sao. Lệnh "Khóa ngay" của phụ huynh
        thì giữ nguyên: đó là quyết định có chủ đích, không phải chính sách cũ."""
        if not self.policy_expired(now) or (decision.state == "block" and self.store.parent_locked()):
            return decision
        note = EXPIRED_REASON.format(days=f"{self.config.policy_grace_days:g}")
        reason = f"{decision.reason} {note}" if decision.reason else note
        return Decision("remind", None, reason, decision.remaining_minutes, decision.warning if decision.state == "remind" else None, cause=decision.cause)

    # ---- biểu tượng khay phải hiện thì mới chạy (F5.9) -----------------------------------------------

    def note_tray(self) -> None:
        """Tray vừa hỏi agent qua cổng nội bộ: biểu tượng đang chạy."""
        self._tray_seen = self.steady()

    def tray_ok(self) -> bool:
        """Có được chạy tiếp không. Quá `TRAY_GRACE_SECONDS` không thấy Tray thì tự dừng: bỏ mọi chặn, không ghi, không gửi gì,
        để không bao giờ có chuyện agent theo dõi trong khi trẻ không thấy biểu tượng. Tray chạy lại là làm tiếp."""
        if not self.config.require_tray:
            return True
        now = self.steady()
        if self._tray_seen is None and self._waiting_since is None:
            self._waiting_since = now  # mới khởi động: cho Tray thời gian bật lên
        missing = now - (self._tray_seen if self._tray_seen is not None else self._waiting_since) > TRAY_GRACE_SECONDS
        if missing and not self.paused:
            log.warning("Không thấy biểu tượng khay quá %.0f giây: agent tự dừng (không ghi, không chặn, không gửi gì).", TRAY_GRACE_SECONDS)
            self.actions.release()
            self.sites.forget()
        elif not missing and self.paused:
            log.info("Biểu tượng khay đã chạy lại: agent làm tiếp.")
        self.paused = missing
        return not missing

    # ---- chống chỉnh đồng hồ (F1.5) ----------------------------------------------------------

    def watch_clock(self) -> None:
        """Gọi ở mỗi lần lấy mẫu. So giờ thật với mốc lần trước: nó phải đi đúng bằng đồng hồ đơn điệu. Đi khác hẳn nghĩa là
        có người vừa đổi giờ máy: nới `offset` đúng bằng cú nhảy để giờ thật đứng yên (lùi 3 giờ không có thêm quota, đẩy qua
        nửa đêm không sang ngày mới), rồi ghi lại. Chạy được cả khi mất mạng."""
        if self.store.state != "active":
            return
        now, steady = self.clock.now(), self.steady()
        if self._clock_mark is not None:
            then, steady_then = self._clock_mark
            jump = (now - then).total_seconds() - (steady - steady_then)
            if abs(jump) > CLOCK_JUMP_SECONDS:
                self._set_offset(self.clock.offset.total_seconds() - jump)
                self._note_clock_change(jump, "jump")
                now = self.clock.now()
        self._clock_mark = (now, steady)

    def align_with_server(self, server_time: str, sent_steady: float) -> None:
        """Gọi sau mỗi heartbeat. Giờ thật ≈ giờ máy chủ + nửa thời gian đi về (cách của Cristian).
        Bắt được cả lần đổi giờ lúc agent đang tắt, mà `watch_clock` không thấy."""
        server_now = parse_iso(server_time)
        if server_now is None or self.store.state != "active":
            return
        steady = self.steady()
        offset = (server_now + timedelta(seconds=(steady - sent_steady) / 2) - self.clock.system_now()).total_seconds()
        change = self.clock.offset.total_seconds() - offset  # giờ máy đã bị dời ngần này so với lần chỉnh trước
        if abs(change) > CLOCK_SKEW_SECONDS:
            self._note_clock_change(change, "server")
        self._set_offset(offset)
        # Đặt lại mốc: giờ thật vừa được chỉnh có chủ đích. Không thì lần lấy mẫu sau tưởng đó là cú nhảy và chỉnh ngược lại.
        self._clock_mark = (self.clock.now(), steady)

    def _set_offset(self, seconds: float) -> None:
        self.clock.offset = timedelta(seconds=seconds)
        self.store.save_clock_offset(seconds)

    def _note_clock_change(self, shift_seconds: float, source: str) -> None:
        log.warning("Giờ máy bị dời %+.0f giây (%s). Agent vẫn tính theo giờ thật và sẽ ghi vào nhật ký.", shift_seconds, source)
        self.store.add_clock_change(iso(self.clock.now()), round(shift_seconds), source)

    # ---- cho Tray UI xem ----------------------------------------------------------------------

    def view(self) -> dict:
        """Ảnh chụp trạng thái cho Tray UI: giờ còn lại, đã dùng, lý do nhắc hoặc chặn. Chỉ đọc sổ tay, không gọi mạng.
        Tính bằng đúng `decide()` và `quota_for()` mà agent dùng để quyết định, nên màn hình của trẻ không bao giờ nói khác agent."""
        state = self.store.state
        view: dict = {"state": state, "version": __version__}
        policy, intact = self._policy()
        policy = policy if intact else None  # bản bị sửa thì không đem số trong đó ra hiện
        if state != "active":
            return view
        now = self.clock.now()
        local = self.clock.local(now)
        decision = self.decide(self.last_app)
        used = self.meter.used_minutes()
        bonus = self.store.bonus_for(self.clock.today().isoformat())
        groups = {"Trò chơi": 0, "Học tập": 0, "Giải trí": 0, "Khác": 0}
        group_of = {a["id"]: a.get("group") for a in (policy or {}).get("apps", [])}
        for app, minutes in self.meter.used_by_app_minutes().items():
            group = group_of.get(app)
            groups[group if group in groups else "Khác"] += minutes
        lock = upcoming_lock(policy, local) if policy else None
        stale_after = self.config.heartbeat_seconds * 2 + 5  # lỡ một nhịp vẫn coi là còn kết nối
        online = self.last_sync_at is not None and (now - self.last_sync_at).total_seconds() <= stale_after
        view |= {
            "online": online,
            "lastSyncAt": iso(self.last_sync_at) if self.last_sync_at else None,
            "today": {
                "usedMinutes": round(used),
                "quotaMinutes": quota_for(policy, local, bonus) if policy else None,
                "bonusMinutes": bonus,
                "remainingMinutes": decision.remaining_minutes if policy else None,
                "byGroup": {name: round(minutes) for name, minutes in groups.items()},
            },
            "decision": {"state": decision.state, "scope": decision.scope, "reason": decision.reason, "warning": decision.warning},
            "currentApp": self.last_app,
            "upcomingLock": {"name": lock["name"], "from": lock["from"]} if lock else None,
            # Lát 1 và 2 chỉ ghi nhật ký. Báo cho trẻ biết để không ai hiểu nhầm rằng máy đang bị khóa thật.
            "enforcing": getattr(self.actions, "enforcing", True),
            "policyExpired": self.policy_expired(now),
            "blockedApp": self.blocked_app,
            "eyeBreaks": self.eye_breaks,
            "pausedUntil": iso(paused) if (paused := self._paused_until(now)) else None,
        }
        return view

    async def _as_child_request(self, call):  # noqa: ANN001, ANN202 - nhận một hàm gọi máy chủ, trả đúng kết quả của hàm đó
        """Việc trẻ nhờ Tray làm trên máy chủ. Máy chủ báo thu hồi (403) hay token hỏng (401) thì xử lý y như lúc đồng bộ."""
        try:
            return await call()
        except Revoked:
            self._on_revoked()
            raise
        except Unauthorized:
            self._on_unauthorized()
            raise

    async def transparency(self) -> dict:
        return await self._as_child_request(self.client.transparency)

    async def my_requests(self) -> list[dict]:
        return await self._as_child_request(self.client.my_requests)

    async def create_request(self, body: dict) -> dict:
        return await self._as_child_request(lambda: self.client.create_request(body))

    async def cancel_request(self, request_id: str) -> dict:
        return await self._as_child_request(lambda: self.client.cancel_request(request_id))

    async def my_missions(self) -> list[dict]:
        return await self._as_child_request(self.client.my_missions)

    async def mission_done(self, mission_id: str) -> dict:
        return await self._as_child_request(lambda: self.client.mission_done(mission_id))

    async def uninstall(self) -> bool:
        """Trẻ tự gỡ, không ai chặn. Báo máy chủ nếu được, nhưng mất mạng không được làm trẻ gỡ không nổi.
        Trả về True nếu máy chủ đã nhận biết; dữ liệu trên máy bị xóa trong cả hai trường hợp."""
        told = True
        try:
            await self.client.uninstall_self()
        except (Unreachable, ApiError):  # Revoked và Unauthorized cũng là ApiError: máy chủ đã coi máy này không còn nữa
            told = False
        self._forget_everything()
        return told

    async def uninstall_by_parent(self, password: str, totp_code: str | None) -> None:
        """Phụ huynh gỡ ngay trên máy trẻ (đề F4.5): chỉ gỡ khi máy chủ nói đúng mật khẩu. Mất mạng thì không kiểm được nên báo lỗi;
        đường tự gỡ của trẻ (`uninstall`) không phụ thuộc vào đây."""
        await self.client.uninstall_by_parent(password, totp_code)
        self._forget_everything()

    def _forget_everything(self) -> None:
        self.store.unpair()
        self.actions.release()

    # ---- đồng bộ với máy chủ ------------------------------------------------------------------

    async def sync_once(self) -> bool:
        """Một vòng: heartbeat -> làm các lệnh -> tải chính sách nếu đã đổi -> gửi các phút mới. True nếu nói chuyện được với máy chủ."""
        if self.store.state != "active":
            return False
        try:
            pending = self.store.clock_changes(MAX_CLOCK_CHANGES)
            hashes = self.store.unreported_app_hashes(MAX_APP_HASHES_PER_SYNC)
            sent_steady = self.steady()
            reply = await self.client.heartbeat(self.store.policy_version(), __version__, [change for _, change in pending], hashes)
            self.store.delete_clock_changes([seq for seq, _ in pending])
            self.store.mark_app_hashes_reported([h["sha256"] for h in hashes])
            self.align_with_server(reply.get("serverTime", ""), sent_steady)
            self.store.save_usage_elsewhere(self.clock.today().isoformat(), reply.get("othersToday", {}))
            refresh = reply["policyStale"] or self.store.policy() is None or self.store.policy_key() is None
            for command in reply["commands"]:
                refresh |= await self._run_command(command)
            if refresh:
                await self._refresh_policy()
            self.meter.flush()
            await self._upload()
            self.last_sync_at = self.clock.now()
            self.store.save_last_contact(self.last_sync_at)
            return True
        except Revoked:
            self._on_revoked()
        except Unauthorized:
            self._on_unauthorized()
        except Unreachable as error:
            log.info("Chưa kết nối được máy chủ (%s). Vẫn đang đếm giờ, sẽ gửi bù sau.", error)
        return False

    def _on_revoked(self) -> None:
        log.warning("Máy chủ báo máy này đã ngừng được quản lý. Agent ngừng ghi và xóa dữ liệu đã thu thập.")
        self.store.stop_managing()
        self.actions.release()

    def _on_unauthorized(self) -> None:
        log.warning("Token của máy không còn hợp lệ. Cần ghép nối lại.")
        self.store.unpair()
        self.actions.release()

    async def _ack(self, command_id: str, state: str) -> bool:
        try:
            await self.client.ack(command_id, state)
            return True
        except (Revoked, Unauthorized):
            raise
        except ApiError as error:
            log.info("Lệnh %s không chuyển sang “%s” được: %s", command_id, state, error)
            return False

    async def _run_command(self, command: dict) -> bool:
        """Báo từng nấc cho máy chủ: đã nhận -> đã áp dụng (hoặc thất bại). Trả về True nếu cần tải lại chính sách."""
        command_id = command["id"]
        if command["state"] == "sent" and not await self._ack(command_id, "received"):
            return False  # lệnh đã bị hủy ở máy chủ: bỏ qua, không áp dụng
        refresh = False
        try:
            if not self.store.was_applied(command_id):
                refresh = apply_command(command, self.store, self.clock)
                self.store.mark_applied(command_id)
        except (UnknownCommand, KeyError, ValueError, TypeError) as error:
            log.warning("Không làm được lệnh %s (%s): %r", command_id, command.get("kind"), error)
            await self._ack(command_id, "failed")
            return False
        await self._ack(command_id, "applied")
        return refresh

    async def _refresh_policy(self) -> None:
        if self.store.policy_key() is None:
            self.store.save_policy_key(await self.client.fetch_policy_key())
            self.store.forget_policy_version()  # tải lại cả bản đang giữ, để có bản kèm chữ ký mà kiểm
        data = await self.client.fetch_policy(self.store.policy_version())
        if data is None:
            return  # 304: chưa đổi
        signature = data.pop("signature", None)
        if not integrity.verify(self.store.policy_key(), data, signature):
            # Có thể máy chủ vừa đổi khóa bí mật: lấy lại khóa một lần rồi kiểm lại. Vẫn sai thì từ chối, giữ bản cũ.
            self.store.save_policy_key(await self.client.fetch_policy_key())
            if not integrity.verify(self.store.policy_key(), data, signature):
                log.warning("Bản chính sách %s tải về không khớp chữ ký: từ chối, giữ bản đang có.", data.get("version"))
                return
        self.store.save_policy(data["version"], data, signature)
        self.store.raise_bonus(self.clock.today().isoformat(), int(data.get("bonusToday", 0)))
        log.info("Đã tải chính sách bản %s.", data["version"])

    async def _upload(self) -> None:
        for _ in range(MAX_BATCHES_PER_SYNC):
            batch = self.store.outbox_batch(UPLOAD_BATCH)
            if not batch:
                return
            await self.client.send_events(batch)
            self.store.outbox_delete([event["clientEventId"] for event in batch])

    # ---- vòng chạy ------------------------------------------------------------------------------

    async def run(self, stop: asyncio.Event) -> None:
        """Chạy tới khi `stop` được bật, hoặc máy ngừng được quản lý."""
        credentials = self.store.credentials()
        if credentials is None or self.store.state != "active":
            raise RuntimeError("Máy chưa được ghép nối.")
        wake = asyncio.Event()
        tasks = [
            asyncio.create_task(self._sample_loop(stop)),
            asyncio.create_task(self._sync_loop(stop, wake)),
            asyncio.create_task(
                listen(credentials.server_url, self.client.access_token, wake, stop,
                       ssl_context=context_for(credentials.server_url, credentials.server_cert))
            ),
        ]
        try:
            await stop.wait()
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    def take_sample(self, sample: Sample) -> Decision | None:
        """Một mẫu, tự lấy hay do Tray gửi tới: kiểm đồng hồ, tính giờ, ra quyết định. Thời gian trôi qua đo bằng đồng hồ đơn điệu từ mẫu trước."""
        now = self.steady()
        elapsed = 0.0 if self._last_tick is None else now - self._last_tick
        self._last_tick = now
        if not self.tray_ok():  # đang tự dừng thì không nhìn gì; thời gian dừng cũng không bị tính bù khi chạy lại
            return None
        self.watch_clock()
        return self.record_sample(sample, elapsed)

    async def _sample_loop(self, stop: asyncio.Event) -> None:
        self.watch_clock()  # đặt mốc đầu tiên
        self._last_tick = self.steady()
        pushed = isinstance(self.sensor, PushedSensor)
        while not await sleep_unless(stop, self.config.sample_seconds):
            try:
                # Tự dừng thì không nhìn gì cả: kiểm trước khi gọi cảm biến, không phải lấy mẫu rồi mới bỏ (F5.9).
                if self.tray_ok() and not pushed:
                    self.take_sample(self.sensor.sample())
                # Mẫu do Tray gửi được xử lý ngay lúc tới (`take_sample` trong cổng nội bộ), để lệnh chặn quay về Tray trong
                # cùng phản hồi: hết giờ thì khóa trong vài giây (F1.2).
            except Exception:  # noqa: BLE001 - một lần lấy mẫu lỗi không được làm chết cả agent
                log.exception("Lấy mẫu lỗi, bỏ qua lần này.")

    async def _sync_loop(self, stop: asyncio.Event, wake: asyncio.Event) -> None:
        failures = 0
        while not stop.is_set():
            if not self.tray_ok():  # tự dừng: không heartbeat, phụ huynh sẽ thấy máy "Ngoại tuyến", đúng với sự thật
                await wait_any(stop, wake, min(self.config.heartbeat_seconds, 5))
                continue
            try:
                ok = await self.sync_once()
            except Exception:  # noqa: BLE001
                log.exception("Đồng bộ lỗi, sẽ thử lại.")
                ok = False
            if self.store.state != "active":
                stop.set()  # thu hồi, gỡ hoặc mất ghép nối: dừng hẳn
                return
            failures = 0 if ok else failures + 1
            await wait_any(stop, wake, self.config.heartbeat_seconds if ok else min(self.config.heartbeat_seconds, 5 * 2**failures))
