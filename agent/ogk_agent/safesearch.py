"""Ép SafeSearch bằng DNS (lát 5, D4, đề F2.5): trả lời tên của công cụ tìm kiếm bằng một CNAME sang tên "an toàn" mà chính
nhà cung cấp công bố cho trường học và gia đình. Máy trẻ vẫn vào được trang tìm kiếm, nhưng luôn ở chế độ lọc nội dung người lớn.

Câu hỏi A/AAAA: proxy hỏi thượng nguồn địa chỉ của tên đích rồi trả CNAME kèm các địa chỉ đó (nslookup hiện tên đích, tên gốc ở
dòng "Aliases"). Các loại câu hỏi khác (đáng chú ý là HTTPS, loại 65, có thể kèm gợi ý địa chỉ IP của máy chủ thường) thì trả
"không có dữ liệu", để trình duyệt quay về hỏi A/AAAA."""

from __future__ import annotations

import re
import struct

from .dns_proxy import HEADER, NOERROR, Query, reply

TYPE_A, TYPE_CNAME, TYPE_AAAA = 1, 5, 28
CLASS_IN = 1
#: TTL của CNAME dựng sẵn: ngắn, để khi agent dừng (trả DNS cũ) máy trẻ không giữ ánh xạ này lâu.
CNAME_TTL = 300

#: Tên -> tên an toàn. YouTube dùng mức chặt nhất (restrict) vì sản phẩm dành cho trẻ 6–11 tuổi.
EXACT = {
    "www.bing.com": "strict.bing.com",
    "bing.com": "strict.bing.com",
    "duckduckgo.com": "safe.duckduckgo.com",
    "www.duckduckgo.com": "safe.duckduckgo.com",
    "www.youtube.com": "restrict.youtube.com",
    "m.youtube.com": "restrict.youtube.com",
    "youtube.com": "restrict.youtube.com",
    "youtubei.googleapis.com": "restrict.youtube.com",
    "youtube.googleapis.com": "restrict.youtube.com",
    "www.youtube-nocookie.com": "restrict.youtube.com",
}
#: Google có tên theo từng nước (google.com.vn, google.co.uk...): khớp mẫu thay vì liệt kê hết.
GOOGLE = re.compile(r"^(www\.)?google\.(com|[a-z]{2}|com\.[a-z]{2}|co\.[a-z]{2})$")
GOOGLE_SAFE = "forcesafesearch.google.com"


def safe_name(name: str) -> str | None:
    """Tên an toàn thay cho `name`, hoặc None nếu đây không phải tên của công cụ tìm kiếm cần ép."""
    if name in EXACT:
        return EXACT[name]
    return GOOGLE_SAFE if GOOGLE.match(name) else None


def encode_name(name: str) -> bytes:
    return b"".join(bytes([len(label)]) + label.encode("ascii") for label in name.split(".")) + b"\0"


def _skip_name(message: bytes, pos: int) -> int:
    """Bỏ qua một tên trong gói (có thể dùng con trỏ nén): trả về vị trí ngay sau tên."""
    while True:
        length = message[pos]
        if length & 0xC0 == 0xC0:
            return pos + 2
        if length == 0:
            return pos + 1
        pos += 1 + length


def address_records(message: bytes, qtype: int) -> list[tuple[int, bytes]]:
    """(TTL, dữ liệu) của các bản ghi A hoặc AAAA trong phần trả lời. Bản ghi loại khác (CNAME trung gian...) bỏ qua."""
    _id, _flags, qdcount, ancount, _ns, _ar = HEADER.unpack_from(message)
    pos = HEADER.size
    for _ in range(qdcount):
        pos = _skip_name(message, pos) + 4
    found = []
    for _ in range(ancount):
        pos = _skip_name(message, pos)
        rtype, rclass, ttl, length = struct.unpack_from("!HHIH", message, pos)
        pos += 10
        if rtype == qtype and rclass == CLASS_IN:
            found.append((ttl, message[pos : pos + length]))
        pos += length
    return found


def build_answer(data: bytes, query: Query, target: str, upstream_answer: bytes | None) -> bytes:
    """CNAME (tên trong câu hỏi -> tên an toàn), kèm các địa chỉ của tên an toàn nếu câu hỏi là A/AAAA."""
    target_bytes = encode_name(target)
    records = struct.pack("!HHHIH", 0xC00C, TYPE_CNAME, CLASS_IN, CNAME_TTL, len(target_bytes)) + target_bytes
    count = 1
    if upstream_answer is not None and query.qtype in (TYPE_A, TYPE_AAAA):
        for ttl, rdata in address_records(upstream_answer, query.qtype):
            records += target_bytes + struct.pack("!HHIH", query.qtype, CLASS_IN, min(ttl, CNAME_TTL), len(rdata)) + rdata
            count += 1
    return reply(data, query, NOERROR, records, count)


def nodata(data: bytes, query: Query) -> bytes:
    """"Tên có tồn tại nhưng không có bản ghi loại này": trình duyệt bỏ qua bản ghi HTTPS và hỏi A/AAAA (sẽ đi qua CNAME ở trên)."""
    return reply(data, query, NOERROR)
