"""Cảm biến "do Tray gửi tới" (lát 4): Windows Service chạy ở session 0, không nhìn thấy cửa sổ của trẻ, nên Tray (chạy trong
phiên của trẻ) lấy mẫu rồi gửi cho agent qua cổng nội bộ. Agent chỉ dùng mẫu còn mới.

Giới hạn phải nói rõ: Tray chạy dưới tài khoản của trẻ, nên trẻ rành máy có thể tự gửi mẫu giả. Agent kiểm được mã tiến trình được
báo có đúng là tệp chương trình được báo, đang chạy không (`verify`); còn ứng dụng nào đang ở trước mặt hay thời gian rảnh tay thì
từ session 0 không tự kiểm được (THREATMODEL)."""

from __future__ import annotations

import ntpath
import time
from collections.abc import Callable

from . import Sample

#: Mẫu cũ hơn ngần này giây thì không dùng: coi như rảnh tay, không tính giờ (Tray treo hay đã tắt; A7 sẽ cho agent tự dừng).
FRESH_SECONDS = 10.0
#: Mẫu "không có gì": không tính giờ, không chặn ứng dụng nào.
NOTHING = Sample(None, float("inf"))


class PushedSensor:
    def __init__(self, verify: Callable[[int], str | None] | None = None, steady: Callable[[], float] = time.monotonic) -> None:
        """`verify(pid)` trả về đường dẫn tệp chương trình của tiến trình đó (None nếu không chạy). None: không kiểm."""
        self._verify = verify
        self._steady = steady
        self._latest: tuple[Sample, float] | None = None

    def push(self, sample: Sample) -> bool:
        """Nhận một mẫu từ Tray. Trả về False (và bỏ mẫu) nếu mã tiến trình không khớp tệp chương trình được báo."""
        if self._verify is not None and sample.pid is not None and sample.path:
            actual = self._verify(sample.pid)
            if actual is None or ntpath.normcase(actual) != ntpath.normcase(sample.path):
                return False
        self._latest = (sample, self._steady())
        return True

    def sample(self) -> Sample:
        if self._latest is None:
            return NOTHING
        sample, at = self._latest
        return sample if self._steady() - at <= FRESH_SECONDS else NOTHING
