"""Dòng lệnh của agent: ghép nối, chạy, xem trạng thái, gỡ.

    python -m ogk_agent pair --server https://192.168.1.5:8443
    python -m ogk_agent run
    python -m ogk_agent tray
    python -m ogk_agent status
    python -m ogk_agent uninstall

Agent luôn chạy ở cửa sổ này, hiện rõ cho trẻ thấy. Không có chế độ chạy ẩn (Quy định 4)."""

from __future__ import annotations

import argparse
import asyncio
import logging
import shutil
import sys
import threading
from datetime import timedelta
from pathlib import Path

from . import __version__, acl, service
from .actions import LogOnlyActions, TrayActions
from .agent import Agent
from .api import ApiError, ServerClient, Unreachable
from .clock import Clock
from .config import SYSTEM_DATA_DIR, AgentConfig, default_data_dir, user_data_dir
from .enroll import consent_text, is_agreement, pair
from .fingerprint import machine_fingerprint
from .local_api import LocalApi
from .store import LocalStore
from .tls import InsecureServer, fetch_certificate, fingerprint, require_https

log = logging.getLogger("ogk_agent")

#: `_run` trả mã này khi máy vừa được gỡ trong lúc chạy (trẻ bấm "Gỡ" ở biểu tượng khay, hoặc phụ huynh xóa máy): dịch vụ tự gỡ mình.
UNINSTALLED = 2
#: Agent vừa ngừng (thu hồi hoặc gỡ) thì cổng nội bộ còn trả lời thêm chừng này giây, để Tray kịp biết lý do thay vì tưởng agent hỏng.
LINGER_SECONDS = 12.0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ogk-agent", description="Giờ Xanh – phần mềm trên máy của trẻ.")
    parser.add_argument("--data-dir", type=Path, default=None, help="Thư mục lưu dữ liệu của agent (mặc định: %%LOCALAPPDATA%%\\OGK-Agent).")
    parser.add_argument("--timezone", default="Asia/Ho_Chi_Minh", help="Múi giờ của gia đình, khớp với máy chủ.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("pair", help="Ghép nối máy này với tài khoản của bố mẹ.")
    p.add_argument("--server", required=True, help="Địa chỉ máy chủ, ví dụ https://192.168.1.5:8443 (http:// chỉ khi máy chủ chạy trên chính máy này).")
    p.add_argument("--code", help="Mã 8 ký tự bố mẹ đọc cho bạn (không có thì sẽ hỏi).")
    p.add_argument("--ca", type=Path, help="Tệp chứng chỉ CA của gia đình (PEM) để ghim; không có thì ghim chứng chỉ máy chủ đang dùng.")
    p.add_argument("--fingerprint", help="Dấu vân tay SHA-256 của chứng chỉ máy chủ (bố mẹ chép từ máy chủ), để khỏi phải so bằng mắt.")
    r = sub.add_parser("run", help="Chạy agent.")
    r.add_argument("--heartbeat", type=float, default=60.0, help="Số giây giữa hai lần báo về máy chủ.")
    r.add_argument("--sample", type=float, default=5.0, help="Số giây giữa hai lần xem đang mở ứng dụng nào.")
    r.add_argument("--enforce", action="store_true", help="Chặn thật: đóng ứng dụng bị chặn (mặc định chỉ ghi nhật ký).")
    r.add_argument("--dns", action="store_true", help="Bật DNS proxy ở 127.0.0.1:53 (lát 5): chặn tên miền khi có --enforce.")
    r.add_argument(
        "--http-proxy", type=int, nargs="?", const=8899, default=None, metavar="CỔNG",
        help="Bật proxy HTTP/HTTPS cục bộ ở 127.0.0.1 (mặc định cổng 8899): chặn theo đường dẫn với trang http://, theo tên miền với https://.",
    )
    t = sub.add_parser("tray", help="Mở biểu tượng Giờ Xanh ở khay hệ thống (cần agent đang chạy bằng “run”).")
    t.add_argument("--poll", type=float, default=5.0, help="Số giây giữa hai lần hỏi agent.")
    sub.add_parser("status", help="Xem agent đang ở trạng thái nào.")
    sub.add_parser("setup-folder", help="(Cửa sổ quản trị) Tạo thư mục dữ liệu cho cả máy trong ProgramData, chỉ SYSTEM và Administrators ghi được.")
    sub.add_parser("uninstall", help="Gỡ agent khỏi máy này.")
    i = sub.add_parser("install-service", help="(Cửa sổ quản trị) Cài agent thành dịch vụ Windows dưới SYSTEM, tự khởi động lại khi bị tắt.")
    i.add_argument("--enforce", action="store_true", help="Chặn thật (Tray khóa máy, đóng ứng dụng theo lệnh của dịch vụ).")
    i.add_argument("--child-user", help="Tên tài khoản Windows của trẻ, để kiểm tài khoản đó không phải quản trị viên (đề F5.7).")
    sub.add_parser("check-account", help="Chạy bằng tài khoản của trẻ: kiểm tài khoản này có phải quản trị viên không (đề F5.7).")
    sub.add_parser("uninstall-service", help="(Cửa sổ quản trị) Gỡ dịch vụ, biểu tượng tự chạy, và toàn bộ dữ liệu của agent.")
    d = sub.add_parser("dns-proxy", help="Chạy riêng DNS proxy để thử (lát 5): chuyển tiếp mọi truy vấn, chưa chặn gì.")
    d.add_argument("--port", type=int, default=53)
    d.add_argument("--upstream", action="append", default=None, help="Máy DNS thượng nguồn, ví dụ 8.8.8.8 (lặp lại để thêm).")
    s = sub.add_parser("service", help="Chỉ để Windows gọi khi chạy dịch vụ (không chạy tay).")
    s.add_argument("--enforce", action="store_true")
    return parser


def _config(args: argparse.Namespace) -> AgentConfig:
    kwargs = {"data_dir": args.data_dir or default_data_dir(), "timezone": args.timezone}
    if args.command == "run":
        kwargs |= {"heartbeat_seconds": args.heartbeat, "sample_seconds": args.sample}
    return AgentConfig(**kwargs)


def _ask_child(claim: dict) -> bool:
    print()
    print(consent_text(claim))
    print()
    return is_agreement(input("Nếu bạn đồng ý, gõ “đồng ý” rồi nhấn Enter (nhấn Enter không gõ gì là KHÔNG đồng ý): "))


class NotConfirmed(Exception):
    """Dấu vân tay chứng chỉ không khớp, hoặc bố mẹ chưa xác nhận: không ghép nối."""


def _same_fingerprint(a: str, b: str) -> bool:
    def plain(text: str) -> str:
        return text.split("=", 1)[-1].replace(":", "").strip().upper()  # nhận cả dạng "sha256 Fingerprint=AB:CD..." của openssl

    return plain(a) == plain(b)


def _certificate_to_pin(args: argparse.Namespace) -> str | None:
    """Chứng chỉ sẽ ghim (đề F5.3). http:// tới chính máy này thì không có gì để ghim. Bố mẹ không xác nhận thì None và không ghép nối."""
    if not args.server.startswith("https://"):
        return None
    if args.ca:
        return args.ca.read_text(encoding="ascii")
    pem = fetch_certificate(args.server)
    seen = fingerprint(pem)
    if args.fingerprint:
        if _same_fingerprint(seen, args.fingerprint):
            return pem
        raise NotConfirmed(f"Dấu vân tay KHÔNG khớp: máy chủ đang trình {seen}. Có thể có kẻ đứng giữa. Không ghép nối.")
    print(f"Dấu vân tay chứng chỉ máy chủ (SHA-256): {seen}")
    print("Bố mẹ so với dấu vân tay in ở máy chủ (xem README của server). Giống hệt thì mới tiếp tục.")
    if input("Gõ “giống” nếu giống hệt: ").strip().lower() not in ("giống", "giong"):
        raise NotConfirmed("Chưa xác nhận dấu vân tay nên không ghép nối.")
    return pem


async def _pair(config: AgentConfig, args: argparse.Namespace) -> int:
    try:
        require_https(args.server)
        pem = _certificate_to_pin(args)
    except (InsecureServer, NotConfirmed) as error:
        print(error)
        return 1
    except OSError as error:  # ssl.SSLError cũng là OSError
        print(f"Không đọc được chứng chỉ của máy chủ ({error}). Kiểm tra địa chỉ và mạng rồi thử lại.")
        return 1
    store = LocalStore(config.db_path)
    if store.state == "active":
        print("Máy này đã được ghép nối. Muốn ghép lại, hãy chạy “uninstall” trước.")
        store.close()
        return 1
    client = ServerClient(args.server, server_cert=pem, fingerprint=machine_fingerprint())
    try:
        code = (args.code or input("Nhập mã 8 ký tự bố mẹ đọc cho bạn (chữ thường hay có gạch cũng được): ")).strip()
        if await pair(client, store, code, _ask_child):
            print("Đã ghép nối. Chạy “python -m ogk_agent run” để bắt đầu.")
            return 0
        print("Bạn không đồng ý nên máy chưa được ghép nối. Không có gì được ghi lại.")
        return 1
    except Unreachable:
        print("Không kết nối được máy chủ. Kiểm tra địa chỉ và mạng rồi thử lại.")
        return 1
    except ApiError as error:
        print(f"Không ghép nối được: {error}")
        return 1
    finally:
        await client.aclose()
        store.close()


async def _run(
    config: AgentConfig, *, enforce: bool = False, dns: bool = False, own_dns: bool = False, external_stop: threading.Event | None = None,
    http_proxy: int | None = None,
) -> int:
    store = LocalStore(config.db_path)
    credentials = store.credentials()
    if store.state != "active" or credentials is None:
        print("Máy này chưa được ghép nối (hoặc đã thu hồi). Hãy chạy “pair” trước.")
        store.close()
        return 1
    if sys.platform != "win32":
        print("Agent chỉ chạy trên Windows.")
        store.close()
        return 1
    from .sensors.pushed import PushedSensor
    from .sensors.windows import WindowsSensor

    client = ServerClient(credentials.server_url, credentials.token, server_cert=credentials.server_cert, fingerprint=machine_fingerprint())
    # Chặn thật do Tray làm trong phiên của trẻ (agent có thể là dịch vụ ở session 0, không khóa được màn hình): agent chỉ ra lệnh.
    actions = TrayActions() if enforce else LogOnlyActions()
    # Lát 4: agent không tự nhìn cửa sổ nữa mà dùng mẫu Tray gửi tới (chuẩn bị chạy thành dịch vụ ở session 0, không thấy màn hình).
    # Vẫn kiểm mã tiến trình Tray báo có khớp tệp chương trình đang chạy không.
    agent = Agent(config, store, client, PushedSensor(verify=WindowsSensor().image_path), actions, Clock(config.timezone))
    print(f"Giờ Xanh {__version__} đang chạy trên máy này. Bố mẹ thấy: thời gian dùng máy và tên ứng dụng bạn mở.")
    print("Bố mẹ KHÔNG thấy: tin nhắn, phím gõ, ảnh màn hình, camera, micro, mật khẩu. Nhấn Ctrl+C để dừng.")
    if enforce:
        print("Đang chặn thật: ứng dụng bị chặn sẽ được đóng, và biểu tượng khay nói rõ lý do.")
    else:
        print("(Chưa chặn thật: chỉ đếm giờ và ghi nhật ký. Chạy với --enforce để chặn thật.)")
    stop = asyncio.Event()
    if external_stop is not None:  # dịch vụ: Service Control Manager bảo dừng (luồng khác) thì dừng vòng chạy này
        loop = asyncio.get_running_loop()
        threading.Thread(target=lambda: (external_stop.wait(), loop.call_soon_threadsafe(stop.set)), daemon=True).start()
    # Cài cho cả máy: Tray chạy dưới tài khoản của trẻ phải đọc được tệp cổng nội bộ (mọi tệp khác trong thư mục thì không).
    api = LocalApi(agent, config.data_dir, share_with_users=config.data_dir == SYSTEM_DATA_DIR)
    await api.start()
    print("Cổng nội bộ cho biểu tượng khay đang mở. Mở biểu tượng bằng: python -m ogk_agent tray")
    print("Không thấy biểu tượng quá 60 giây thì agent tự dừng (không ghi gì) cho tới khi biểu tượng chạy lại.")
    proxies = await _start_dns(config, agent, enforce=enforce, own_dns=own_dns) if dns else []
    if http_proxy is not None:
        from .http_proxy import HttpProxy

        web = HttpProxy(agent.dns_filter().reason_for, port=http_proxy)
        try:
            await web.start()
            proxies.append(web)
            print(f"Proxy HTTP/HTTPS đang nghe 127.0.0.1:{web.port}. Đặt trình duyệt hoặc Windows dùng proxy này"
                  " (Cài đặt > Mạng > Proxy). Không giải mã HTTPS, không ghi đường dẫn nào.")
        except OSError as error:
            print(f"Không mở được proxy HTTP ở cổng {http_proxy} ({error}).")
    try:
        await agent.run(stop)
        if store.state != "active":
            await asyncio.sleep(LINGER_SECONDS)
    finally:
        if own_dns:
            _restore_dns(config.data_dir)  # trả DNS cũ TRƯỚC khi tắt proxy: không có lúc nào máy mất DNS
        for proxy in proxies:
            await proxy.stop()
        await api.stop()
        agent.meter.flush()  # phần lẻ chưa gửi vẫn nằm trong sổ tay, lần chạy sau sẽ gửi tiếp
        await client.aclose()
        reason = store.state
        store.close()
    if reason == "unpaired":
        _remove_data(config)  # trẻ gỡ từ biểu tượng khay, hoặc token hỏng: dọn nốt file sổ tay (lúc đang chạy thì Windows chưa cho xóa)
    if reason != "active":
        print("Máy này đã ngừng được quản lý (thu hồi đồng thuận, gỡ, hoặc mất ghép nối). Agent đã ngừng ghi và xóa dữ liệu đã thu thập.")
    return UNINSTALLED if reason == "unpaired" else 0


def _setup_folder(folder: Path) -> int:
    """Lát 4 (đề F5.7): thư mục dữ liệu cho cả máy, tài khoản thường (của trẻ) không ghi được, không đọc được token."""
    if not acl.is_admin():
        print("Cần chạy trong cửa sổ quản trị (chuột phải Terminal, chọn Run as administrator).")
        return 1
    folder.mkdir(parents=True, exist_ok=True)
    acl.lock_down(folder)
    print(f"Đã tạo {folder}: SYSTEM và Administrators toàn quyền; tài khoản thường chỉ xem được danh sách tệp, không đọc được agent.db.")
    print("Từ giờ agent và biểu tượng khay tự dùng thư mục này.")
    return 0


#: Cách đổi tài khoản của trẻ thành người dùng thường. Giờ Xanh chỉ hướng dẫn, không tự đổi quyền tài khoản của ai.
STANDARD_USER_STEPS = (
    "Đổi tài khoản của trẻ thành Người dùng tiêu chuẩn: Cài đặt > Tài khoản > Người dùng khác (hoặc Gia đình) > chọn tài khoản của trẻ "
    "> Thay đổi loại tài khoản > Người dùng tiêu chuẩn. Phụ huynh giữ một tài khoản quản trị riêng, có mật khẩu."
)


def _warn_child_account(child_user: str | None) -> None:
    """Đề F5.7: tài khoản trẻ không thuộc Administrators. Là quản trị viên thì trẻ gỡ được ACL, tắt dịch vụ, đổi DNS..."""
    try:
        admins = acl.administrators()
    except OSError as error:
        print(f"Không kiểm được nhóm Administrators ({error}). {STANDARD_USER_STEPS}")
        return
    if child_user is None:
        print(f"Các tài khoản quản trị viên trên máy này: {', '.join(admins)}. Tài khoản của trẻ không được nằm trong danh sách này.")
        print("(Thêm --child-user <tên> để Giờ Xanh tự kiểm.)")
    elif acl.is_administrator(child_user, admins):
        print(f"CẢNH BÁO: tài khoản “{child_user}” đang là quản trị viên, nên các giới hạn của Giờ Xanh có thể bị vượt qua.")
        print(STANDARD_USER_STEPS)
    else:
        print(f"Tốt: tài khoản “{child_user}” không phải quản trị viên.")


def _check_account() -> int:
    """Chạy bằng chính tài khoản của trẻ. Trả về 1 nếu là quản trị viên, để phụ huynh (hay kịch bản cài) biết."""
    if acl.current_account_is_administrator():
        print("Tài khoản này đang là quản trị viên. " + STANDARD_USER_STEPS)
        return 1
    print("Tài khoản này là người dùng tiêu chuẩn: đúng như đề yêu cầu (F5.7).")
    return 0


def _install_service(*, enforce: bool, child_user: str | None = None) -> int:
    """Lát 4 (mục 4.1): dịch vụ dưới SYSTEM, thư mục ProgramData có ACL, biểu tượng khay tự chạy khi đăng nhập."""
    if not acl.is_admin():
        print("Cần chạy trong cửa sổ quản trị (chuột phải Terminal, chọn Run as administrator).")
        return 1
    _warn_child_account(child_user)
    if _setup_folder(SYSTEM_DATA_DIR) != 0:
        return 1
    system_db, user_db = SYSTEM_DATA_DIR / "agent.db", user_data_dir() / "agent.db"
    if not system_db.exists() and user_db.exists():
        # Máy đã ghép nối khi chạy thử: chuyển sổ tay sang thư mục có ACL, không để token nằm lại chỗ trẻ đọc được.
        for suffix in ("", "-wal", "-shm"):
            source = Path(f"{user_db}{suffix}")
            if source.exists():
                shutil.move(str(source), f"{system_db}{suffix}")
        print(f"Đã chuyển sổ tay đã ghép nối sang {SYSTEM_DATA_DIR}.")
    if not system_db.exists():
        print(f"Chưa ghép nối: chạy “python -m ogk_agent --data-dir \"{SYSTEM_DATA_DIR}\" pair --server ...” trong cửa sổ này trước.")
        return 1
    python, pythonw, pythonpath = service.interpreter_paths()
    service.install(python, pythonw, pythonpath, SYSTEM_DATA_DIR, enforce=enforce)
    print(f"Đã cài dịch vụ “{service.DISPLAY_NAME}” chạy dưới SYSTEM, tự khởi động lại khi bị tắt.")
    print("Biểu tượng khay sẽ tự mở mỗi khi đăng nhập. Mở ngay bây giờ: python -m ogk_agent tray")
    if enforce:
        print("Chặn thật: trình duyệt tắt DNS-over-HTTPS (Chrome, Edge, Brave, Firefox hiện \"do tổ chức quản lý\"); tường lửa chặn DNS đi thẳng"
              " ra ngoài (cổng 53, 853) cho người dùng đăng nhập, luật tên \"Gio Xanh: ...\". Gỡ dịch vụ là gỡ hết.")
    return 0


def _uninstall_service() -> int:
    """Gỡ dịch vụ, mục tự chạy, rồi gỡ agent như trẻ tự gỡ (báo máy chủ, xóa dữ liệu) và xóa thư mục ProgramData."""
    if not acl.is_admin():
        print("Cần chạy trong cửa sổ quản trị (chuột phải Terminal, chọn Run as administrator).")
        return 1
    for note in service.uninstall():
        log.info("Bỏ qua: %s", note)
    _restore_dns(SYSTEM_DATA_DIR)  # dịch vụ thường đã trả DNS lúc dừng; còn sót (bị tắt ngang) thì trả ở đây
    code = asyncio.run(_uninstall(AgentConfig(data_dir=SYSTEM_DATA_DIR)))
    if SYSTEM_DATA_DIR.exists():
        acl.reset(SYSTEM_DATA_DIR)
        shutil.rmtree(SYSTEM_DATA_DIR, ignore_errors=True)
    print("Đã gỡ dịch vụ, biểu tượng tự chạy và toàn bộ dữ liệu của Giờ Xanh trên máy này.")
    return code


def _service(config: AgentConfig, *, enforce: bool) -> int:
    """Windows gọi lệnh này khi chạy dịch vụ: không có cửa sổ dòng lệnh, nên ghi mọi thứ vào service.log (thư mục có ACL)."""
    config.data_dir.mkdir(parents=True, exist_ok=True)
    stream = open(config.data_dir / "service.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115 - mở suốt đời dịch vụ
    sys.stdout = sys.stderr = stream
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", stream=stream, force=True)

    def body(stop_requested: threading.Event) -> int:
        if asyncio.run(_run(config, enforce=enforce, dns=True, own_dns=True, external_stop=stop_requested)) == UNINSTALLED:
            _remove_installation(config.data_dir, stream)
        return 0  # dừng bình thường (được bảo dừng, bị thu hồi, đã gỡ): Service Recovery không chạy lại

    service.ServiceHost(body).run()
    return 0


async def _start_dns(config: AgentConfig, agent: Agent, *, enforce: bool, own_dns: bool) -> list:
    """Lát 5: DNS proxy ở 127.0.0.1:53 (và [::1]:53 nếu máy có IPv6). `own_dns` (dịch vụ): lấy máy DNS card mạng đang dùng làm thượng
    nguồn, bật proxy, rồi mới trỏ card mạng về proxy (D3)."""
    from . import system_dns
    from .dns_proxy import DnsProxy

    upstreams = list(config.dns_upstreams)
    if own_dns:
        try:
            upstreams = system_dns.current_upstreams(config.data_dir)
        except (OSError, ValueError) as error:
            log.warning("Không đọc được DNS của card mạng (%s), dùng %s.", error, ", ".join(upstreams))
    proxies = []
    for host in ("127.0.0.1", "::1"):
        proxy = DnsProxy([(u, 53) for u in upstreams], host=host, decide=agent.dns_filter(), rewrite=agent.dns_rewrite())
        try:
            await proxy.start()
            proxies.append(proxy)
        except OSError as error:
            print(f"Không mở được DNS proxy ở {host}:53 ({error}).")
    if not proxies:
        print("Agent vẫn chạy, chưa lọc tên miền.")
        return []
    print(f"DNS proxy đang nghe {', '.join(p.host for p in proxies)} cổng 53, thượng nguồn {', '.join(upstreams)}"
          + (", chặn tên miền theo chính sách, ép SafeSearch." if enforce else " (chưa chặn: thiếu --enforce)."))
    if own_dns and proxies[0].host == "127.0.0.1":
        try:
            system_dns.point_to_proxy(config.data_dir, ipv6=len(proxies) == 2)
        except OSError as error:
            log.warning("Không trỏ được DNS của card mạng về proxy (%s).", error)
    for proxy in proxies:  # proxy điếc mà DNS của máy vẫn trỏ vào nó thì cả máy không vào được trang nào
        proxy.start_watchdog(on_unhealthy=lambda: _give_back_dns(config.data_dir))
    if own_dns:  # mạng đổi (kết nối lại Wi-Fi...) có thể trả DNS của card về DNS do mạng cấp: trỏ lại, không thì tên bị chặn lọt qua
        keeper = system_dns.DnsKeeper(config.data_dir, list(proxies), ipv6=len(proxies) == 2)
        keeper.start()
        proxies.append(keeper)  # tắt cùng các proxy
    return proxies


def _give_back_dns(data_dir: Path) -> None:
    """DNS proxy không còn trả lời dù đã mở lại ổ cắm: trả DNS của card mạng về như cũ để máy không mất mạng. Chạy lại dịch vụ
    thì lọc tên miền trở lại."""
    log.error("DNS proxy hỏng: trả DNS về như cũ để máy không mất mạng, tạm thời chưa lọc tên miền. Khởi động lại dịch vụ để lọc lại.")
    _restore_dns(data_dir)


def _restore_dns(data_dir: Path) -> None:
    from . import system_dns

    try:
        system_dns.restore(data_dir)
    except (OSError, ValueError) as error:
        log.warning("Không trả lại được DNS cũ (%s). Bản sao lưu vẫn ở %s.", error, data_dir / system_dns.BACKUP_FILE)


def _remove_installation(data_dir: Path, log_stream: object | None = None) -> None:
    """Trẻ tự gỡ (Quy định 4) mà không cần quyền quản trị: dịch vụ chạy dưới SYSTEM tự làm phần cần quyền quản trị.
    Xóa đăng ký dịch vụ (Windows xóa hẳn khi dịch vụ dừng ngay sau đó), mục tự chạy của Tray, rồi cả thư mục dữ liệu."""
    for note in service.remove_self():
        log.info("Bỏ qua: %s", note)
    _restore_dns(data_dir)  # thường đã trả lúc vòng chạy kết thúc; còn sót bản sao lưu (bị tắt ngang) thì trả nốt
    if log_stream is not None:  # service.log nằm trong thư mục sắp xóa: đóng trước
        log_stream.close()
        sys.stdout = sys.stderr = None
    if data_dir.exists():
        acl.reset(data_dir)
        shutil.rmtree(data_dir, ignore_errors=True)


async def _dns_proxy(port: int, upstreams: list[str]) -> int:
    """Lát 5 (D1): chạy riêng DNS proxy để thử bằng `nslookup tên-miền 127.0.0.1`. Không ghi tên miền nào, chỉ đếm."""
    from .dns_proxy import DnsProxy

    proxy = DnsProxy([(host, 53) for host in upstreams], port=port)
    await proxy.start()
    print(f"DNS proxy đang nghe 127.0.0.1:{proxy.port} (UDP và TCP), chuyển lên {', '.join(upstreams)}. Nhấn Ctrl+C để dừng.")
    try:
        while True:
            await asyncio.sleep(10)
            print(f"Đã nhận {proxy.stats['queries']} truy vấn, chuyển tiếp {proxy.stats['forwarded']}, lỗi {proxy.stats['failed']}.")
    finally:
        await proxy.stop()


def _status(config: AgentConfig) -> int:
    if not config.db_path.exists():  # chưa từng ghép nối: đừng tạo file chỉ để xem
        print("Trạng thái: chưa ghép nối")
        return 0
    store = LocalStore(config.db_path)
    credentials = store.credentials()
    clock = Clock(config.timezone)
    clock.offset = timedelta(seconds=store.clock_offset())  # "hôm nay" theo giờ thật, như agent
    labels = {"unpaired": "chưa ghép nối", "active": "đang được quản lý", "revoked": "đã thu hồi hoặc đã gỡ (agent không ghi gì nữa)"}
    print(f"Trạng thái: {labels.get(store.state, store.state)}")
    if credentials:
        used = sum(store.usage_seconds(clock.today().isoformat()).values()) / 60
        print(f"Máy chủ: {credentials.server_url}")
        if credentials.server_cert:
            print(f"Chứng chỉ đã ghim (SHA-256): {fingerprint(credentials.server_cert)}")
        elif credentials.server_url.startswith("https://"):
            print("Chứng chỉ: chưa ghim (máy ghép nối từ bản cũ). Gỡ rồi ghép nối lại để ghim.")
        print(f"Chính sách bản: {store.policy_version()}")
        print(f"Hôm nay đã dùng: {used:.0f} phút. Còn {store.outbox_count()} sự kiện chờ gửi.")
    store.close()
    return 0


async def _uninstall(config: AgentConfig) -> int:
    """Trẻ tự gỡ, không ai chặn: báo cho máy chủ nếu được, nhưng KHÔNG vì mất mạng mà không gỡ được."""
    if not config.db_path.exists():
        print("Agent chưa được ghép nối trên máy này, không có gì để gỡ.")
        return 0
    store = LocalStore(config.db_path)
    credentials = store.credentials()
    if credentials is not None and store.state == "active":
        client = ServerClient(credentials.server_url, credentials.token, server_cert=credentials.server_cert, fingerprint=machine_fingerprint())
        try:
            await client.uninstall_self()
            print("Đã báo cho máy chủ: máy này ngừng được quản lý.")
        except (Unreachable, ApiError) as error:
            print(f"Chưa báo được cho máy chủ ({error}). Vẫn gỡ khỏi máy này; bố mẹ sẽ thấy máy ngoại tuyến.")
        finally:
            await client.aclose()
    store.close()
    _remove_data(config)
    print("Đã xóa toàn bộ dữ liệu của agent trên máy này.")
    return 0


def _remove_data(config: AgentConfig) -> None:
    for suffix in ("", "-wal", "-shm"):
        Path(f"{config.db_path}{suffix}").unlink(missing_ok=True)
    try:
        config.data_dir.rmdir()  # thư mục rỗng cũng dọn nốt
    except OSError:
        pass  # còn file khác của người dùng thì giữ nguyên, không đụng


def _tray(config: AgentConfig, args: argparse.Namespace) -> int:
    try:
        from .tray.app import run_tray
    except ImportError:
        print("Chưa cài phần biểu tượng khay. Chạy: pip install -e \".[tray]\" (trong thư mục agent).")
        return 1
    return run_tray(config.data_dir, poll_seconds=args.poll)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", **({"line_buffering": True} if stream is not sys.stdin else {}))
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # mỗi lần gọi mạng một dòng là quá ồn cho màn hình trẻ đọc
    config = _config(args)
    try:
        if args.command == "pair":
            return asyncio.run(_pair(config, args))
        if args.command == "run":
            code = asyncio.run(_run(config, enforce=args.enforce, dns=args.dns, http_proxy=args.http_proxy))
            return 0 if code == UNINSTALLED else code
        if args.command == "tray":
            return _tray(config, args)
        if args.command == "status":
            return _status(config)
        if args.command == "setup-folder":
            return _setup_folder(SYSTEM_DATA_DIR)
        if args.command == "install-service":
            return _install_service(enforce=args.enforce, child_user=args.child_user)
        if args.command == "check-account":
            return _check_account()
        if args.command == "uninstall-service":
            return _uninstall_service()
        if args.command == "dns-proxy":
            return asyncio.run(_dns_proxy(args.port, args.upstream or ["8.8.8.8", "1.1.1.1"]))
        if args.command == "service":
            return _service(config, enforce=args.enforce)
        return asyncio.run(_uninstall(config))
    except KeyboardInterrupt:
        print("\nĐã dừng agent.")
        return 0
