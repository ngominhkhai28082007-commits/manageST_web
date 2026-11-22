"""Đo sai số đếm giờ của agent (đề F1.3: sai số <= 30 giây mỗi giờ so với đồng hồ bấm tay).

Cách dùng (agent đang chạy bằng `run`, đã ghép nối, Tray đang mở, dữ liệu ở %LOCALAPPDATA%\\OGK-Agent):

    python tools/do_sai_so_gio.py                # đo tới khi bạn bấm Enter lần hai
    python tools/do_sai_so_gio.py --thu 2        # chạy thử 2 phút để kiểm công cụ trước khi đo một giờ

Công cụ đọc sổ tay của agent (chỉ đọc, không ghi) lúc bắt đầu và lúc kết thúc, lấy hiệu số giây agent đã tính, rồi so với thời gian
trôi qua theo đồng hồ đơn điệu của máy. Bạn nên bấm thêm đồng hồ trên điện thoại cùng lúc để đối chiếu hai đồng hồ.
Trong lúc đo phải dùng máy liên tục: cứ vài phút có thao tác chuột hoặc bàn phím (quá 5 phút không thao tác thì agent không tính),
không khóa màn hình, không để máy ngủ. Kết quả ghi thêm vào docs/ky-thuat-mang/du-lieu-do/f13_sai_so_gio.json."""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "agent"))

from ogk_agent.clock import Clock  # noqa: E402
from ogk_agent.config import AgentConfig, default_data_dir  # noqa: E402
from ogk_agent.store import LocalStore  # noqa: E402

OUT = ROOT / "docs" / "ky-thuat-mang" / "du-lieu-do" / "f13_sai_so_gio.json"


def used_seconds(config: AgentConfig) -> float:
    """Tổng số giây agent đã tính cho hôm nay (mọi ứng dụng cộng lại)."""
    store = LocalStore(config.db_path)
    try:
        clock = Clock(config.timezone)
        clock.offset = timedelta(seconds=store.clock_offset())
        return sum(store.usage_seconds(clock.today().isoformat()).values())
    finally:
        store.close()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # cửa sổ Windows cũ mặc định cp1252
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=None, help="Thư mục dữ liệu của agent (mặc định: như agent).")
    parser.add_argument("--timezone", default="Asia/Ho_Chi_Minh")
    parser.add_argument("--thu", type=float, default=None, metavar="PHÚT", help="Tự dừng sau chừng này phút (để chạy thử).")
    parser.add_argument("--ghi-chu", default="", help="Điều kiện đo: máy nào, có khóa hoặc ngủ không...")
    args = parser.parse_args()

    config = AgentConfig(data_dir=args.data_dir or default_data_dir(), timezone=args.timezone)
    if not config.db_path.exists():
        print("Chưa ghép nối: không thấy sổ tay của agent. Chạy `python -m ogk_agent pair ...` trước.")
        return 1

    before = used_seconds(config)
    start = time.monotonic()
    print(f"Bắt đầu lúc {datetime.now():%H:%M:%S}. Agent đang ghi {before:.1f} giây cho hôm nay.")
    print("BẤM ĐỒNG HỒ ĐIỆN THOẠI NGAY BÂY GIỜ, rồi dùng máy liên tục (cứ vài phút có thao tác).")
    if args.thu:
        print(f"Chế độ chạy thử: tự dừng sau {args.thu:g} phút.")
        time.sleep(args.thu * 60)
    else:
        input("Hết giờ thì bấm Enter ở đây VÀ dừng đồng hồ điện thoại cùng lúc... ")
    elapsed = time.monotonic() - start
    after = used_seconds(config)
    counted = after - before
    error = counted - elapsed

    print(f"Đồng hồ máy: {elapsed:.1f} giây ({elapsed / 60:.2f} phút)")
    print(f"Agent tính:  {counted:.1f} giây ({counted / 60:.2f} phút)")
    print(f"Sai số:      {error:+.1f} giây; quy ra mỗi giờ: {error * 3600 / elapsed:+.1f} giây (đề yêu cầu trong khoảng ±30)")
    print("Nhập thêm số phút:giây trên đồng hồ điện thoại vào bảng của bạn để đối chiếu.")

    runs = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
    runs.append({
        "thoiDiem": datetime.now().isoformat(timespec="seconds"),
        "may": platform.node(),
        "heDieuHanh": platform.platform(),
        "giayDongHoMay": round(elapsed, 1),
        "giayAgentTinh": round(counted, 1),
        "saiSoGiay": round(error, 1),
        "saiSoQuyRaMoiGio": round(error * 3600 / elapsed, 1),
        "chuKyLayMauGiay": 5.0,
        "ghiChu": args.ghi_chu,
    })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(runs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Đã ghi thêm vào {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
