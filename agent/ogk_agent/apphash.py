"""Dấu vân tay tệp chương trình (đề F2.1): SHA-256 của tệp .exe, để đổi tên `game.exe` thành `notepad.exe` vẫn bị nhận ra.

Chỉ băm tệp chương trình (không bao giờ đọc tài liệu hay dữ liệu của trẻ). Mỗi bản tệp chỉ băm một lần: nhớ theo đường dẫn, thời điểm sửa
và kích thước; ứng dụng tự cập nhật thì tệp đổi và được băm lại."""

from __future__ import annotations

import hashlib
import os

#: Tệp lớn hơn thế này thì không băm (băm chạy chung vòng lặp với agent, không được làm nó đứng lâu). Trò chơi to vẫn nhận theo tên.
MAX_BYTES = 512 * 1024 * 1024
CHUNK = 1024 * 1024


class FileHasher:
    def __init__(self) -> None:
        self._cache: dict[tuple[str, int, int], str | None] = {}

    def digest(self, path: str) -> str | None:
        """SHA-256 viết thường của tệp, hoặc None nếu không đọc được hay tệp quá lớn."""
        try:
            info = os.stat(path)
        except OSError:
            return None
        key = (os.path.normcase(path), info.st_mtime_ns, info.st_size)
        if key not in self._cache:
            self._cache[key] = None if info.st_size > MAX_BYTES else _sha256(path)
        return self._cache[key]


def _sha256(path: str) -> str | None:
    digest = hashlib.sha256()
    try:
        with open(path, "rb") as file:
            while chunk := file.read(CHUNK):
                digest.update(chunk)
    except OSError:
        return None
    return digest.hexdigest()
