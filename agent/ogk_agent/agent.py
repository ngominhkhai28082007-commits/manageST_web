"""Bộ não của agent: nhìn trẻ đang dùng máy thế nào, đếm giờ, đối chiếu chính sách, và giữ liên lạc với máy chủ.

Ba việc chạy song song: lấy mẫu (mỗi vài giây), đồng bộ (heartbeat mỗi 60 giây, hoặc ngay khi có "chuông"), và lắng nghe chuông.
Bất cứ lúc nào máy chủ báo máy đã ngừng được quản lý (403), mọi thứ dừng ngay và dữ liệu đã thu thập bị bỏ khỏi máy (Quy định 4)."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime

from . import __version__
from .actions import Actions, LogOnlyActions
from .aio import sleep_unless, wait_any
from .api import ApiError, Revoked, ServerClient, Unauthorized, Unreachable
from .chime import listen
from .clock import Clock, iso
from .commands import UnknownCommand, apply_command
from .config import AgentConfig
from .policy import Decision, evaluate, quota_for, upcoming_lock
from .sensors import UNKNOWN_APP, Sample, Sensor
from .store import LocalStore
from .usage import UsageMeter

log = logging.getLogger("ogk_agent")

#: Một lần lấy mẫu tính tối đa bằng ngần này chu kỳ: máy ngủ đông hay treo vài giờ không bị tính là dùng vài giờ.
MAX_GAP_TICKS = 3
UPLOAD_BATCH = 500
MAX_BATCHES_PER_SYNC = 20
#: Các khóa máy chủ thêm vào bản chính sách để xem; không phải chính sách.
SERVER_VIEW_KEYS = {"version", "bonusToday", "quotaToday"}


class Agent:
    def __init__(self, config: AgentConfig, store: LocalStore, client: ServerClient, sensor: Sensor, actions: Actions, clock: Clock) -> None:
        self.config = config
        self.store = store
        self.client = client
        self.sensor = sensor
        self.actions = actions
        self.clock = clock
        self.meter = UsageMeter(store, clock)
        #: Ứng dụng ở lần lấy mẫu gần nhất, và lần đồng bộ gần nhất nói chuyện được với máy chủ: để Tray UI hiện cho trẻ xem.
        self.last_app: str | None = None
        self.last_sync_at: datetime | None = None

    # ---- đếm giờ và quyết định ----------------------------------------------------------------

    def record_sample(self, sample: Sample, elapsed: float) -> Decision | None:
        """Một lần lấy mẫu: tính giờ nếu trẻ đang thật sự dùng máy, rồi đối chiếu chính sách."""
        if self.store.state != "active":
            return None
        self.last_app = sample.app
        if sample.idle_seconds < self.config.idle_seconds and elapsed > 0:
            self.meter.record(sample.app or UNKNOWN_APP, min(elapsed, self.config.sample_seconds * MAX_GAP_TICKS))
        decision = self.decide(sample.app)
        self.actions.apply(decision, sample.app)
        return decision

    def decide(self, app: str | None) -> Decision:
        policy = self.store.policy()
        if policy is None:
            return Decision("allow")  # chưa tải được chính sách thì chưa chặn gì
        now = self.clock.now()
        return evaluate(
            policy,
            now=self.clock.local(now),
            used_minutes=self.meter.used_minutes(),
            used_by_app=self.meter.used_by_app_minutes(),
            bonus_minutes=self.store.bonus_for(self.clock.today().isoformat()),
            app=app,
            allowed_apps=self.store.allowed_apps(now),
        )

    # ---- cho Tray UI xem ----------------------------------------------------------------------

    def view(self) -> dict:
        """Ảnh chụp trạng thái cho Tray UI: giờ còn lại, đã dùng, lý do nhắc hoặc chặn. Chỉ đọc sổ tay, không gọi mạng.
        Tính bằng đúng `decide()` và `quota_for()` mà agent dùng để quyết định, nên màn hình của trẻ không bao giờ nói khác agent."""
        state = self.store.state
        view: dict = {"state": state, "version": __version__}
        policy = self.store.policy()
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
            "decision": {"state": decision.state, "scope": decision.scope, "reason": decision.reason},
            "currentApp": self.last_app,
            "upcomingLock": {"name": lock["name"], "from": lock["from"]} if lock else None,
            # Lát 1 và 2 chỉ ghi nhật ký. Báo cho trẻ biết để không ai hiểu nhầm rằng máy đang bị khóa thật.
            "enforcing": not isinstance(self.actions, LogOnlyActions),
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

    async def uninstall(self) -> bool:
        """Trẻ tự gỡ, không ai chặn. Báo máy chủ nếu được, nhưng mất mạng không được làm trẻ gỡ không nổi.
        Trả về True nếu máy chủ đã nhận biết; dữ liệu trên máy bị xóa trong cả hai trường hợp."""
        told = True
        try:
            await self.client.uninstall_self()
        except (Unreachable, ApiError):  # Revoked và Unauthorized cũng là ApiError: máy chủ đã coi máy này không còn nữa
            told = False
        self.store.unpair()
        self.actions.release()
        return told

    # ---- đồng bộ với máy chủ ------------------------------------------------------------------

    async def sync_once(self) -> bool:
        """Một vòng: heartbeat -> làm các lệnh -> tải chính sách nếu đã đổi -> gửi các phút mới. True nếu nói chuyện được với máy chủ."""
        if self.store.state != "active":
            return False
        try:
            reply = await self.client.heartbeat(self.store.policy_version(), __version__)
            refresh = reply["policyStale"] or self.store.policy() is None
            for command in reply["commands"]:
                refresh |= await self._run_command(command)
            if refresh:
                await self._refresh_policy()
            self.meter.flush()
            await self._upload()
            self.last_sync_at = self.clock.now()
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
        data = await self.client.fetch_policy(self.store.policy_version())
        if data is None:
            return  # 304: chưa đổi
        self.store.save_policy(data["version"], {k: v for k, v in data.items() if k not in SERVER_VIEW_KEYS})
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
            asyncio.create_task(listen(credentials.server_url, credentials.token, wake, stop)),
        ]
        try:
            await stop.wait()
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _sample_loop(self, stop: asyncio.Event) -> None:
        last = time.monotonic()
        while not await sleep_unless(stop, self.config.sample_seconds):
            now = time.monotonic()
            try:
                self.record_sample(self.sensor.sample(), now - last)
            except Exception:  # noqa: BLE001 - một lần lấy mẫu lỗi không được làm chết cả agent
                log.exception("Lấy mẫu lỗi, bỏ qua lần này.")
            last = now

    async def _sync_loop(self, stop: asyncio.Event, wake: asyncio.Event) -> None:
        failures = 0
        while not stop.is_set():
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
