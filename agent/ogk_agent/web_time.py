"""Thời gian dùng từng trang web, ước lượng từ DNS (D6, đề F3.2: top 10 tên miền).

DNS chỉ cho biết tên nào vừa được hỏi, không cho biết trẻ ở trang đó bao lâu. Nên agent ước lượng: chỉ khi **trình duyệt đang ở cửa
sổ trước nhất** và trẻ đang thật sự dùng máy, số giây của lần lấy mẫu đó chia đều cho các trang vừa được hỏi trong `SITE_WINDOW`
giây gần nhất. Tổng thời gian các trang vì thế không bao giờ vượt thời gian dùng trình duyệt.

Chỉ giữ **tên miền cấp hai** (`www.lop5.hoc.edu.vn` thành `hoc.edu.vn`), không đường dẫn, không nội dung (Quy định 4). Tên của mạng
phân phối nội dung được tính cho trang chủ của nó (`googlevideo.com` là YouTube); tên quảng cáo, đo lường và hạ tầng của hệ điều hành
không phải trang trẻ mở nên bỏ qua, để top 10 không đầy `gstatic.com` hay `doubleclick.net`."""

from __future__ import annotations

from collections.abc import Collection

from .domain_filter import NEVER_BLOCK_SUFFIXES, is_same_or_subdomain, normalize

#: Một trang còn tính là "đang mở" trong ngần này giây sau lần hỏi DNS gần nhất. Trang đang dùng hỏi lại liên tục (ảnh, video,
#: tên miền con), và câu trả lời của các trang lớn sống 60 đến 300 giây trong bộ đệm của Windows.
SITE_WINDOW = 180.0

#: Tên chương trình của các trình duyệt (`sensors.app_name`). "browser" là Cốc Cốc.
BROWSERS = frozenset({
    "chrome", "msedge", "firefox", "brave", "opera", "vivaldi", "browser", "chromium", "iexplore", "arc", "librewolf", "waterfox",
})

#: Mạng phân phối nội dung -> trang mà trẻ thật sự đang xem.
OWNERS = {
    "googlevideo.com": "youtube.com", "ytimg.com": "youtube.com", "youtube-nocookie.com": "youtube.com", "youtu.be": "youtube.com",
    "ggpht.com": "youtube.com",
    "fbcdn.net": "facebook.com", "fbsbx.com": "facebook.com", "facebook.net": "facebook.com", "fb.com": "facebook.com",
    "cdninstagram.com": "instagram.com",
    "tiktokcdn.com": "tiktok.com", "tiktokcdn-us.com": "tiktok.com", "tiktokv.com": "tiktok.com", "ttwstatic.com": "tiktok.com",
    "nflxvideo.net": "netflix.com", "nflximg.net": "netflix.com", "nflxext.com": "netflix.com", "nflxso.net": "netflix.com",
    "twimg.com": "x.com", "twitter.com": "x.com",
    "rbxcdn.com": "roblox.com",
    "discordapp.com": "discord.com", "discordapp.net": "discord.com", "discord.gg": "discord.com",
    "redd.it": "reddit.com", "redditmedia.com": "reddit.com", "redditstatic.com": "reddit.com",
    "wikimedia.org": "wikipedia.org",
    "zadn.vn": "zalo.me", "zaloapp.com": "zalo.me",
    "scdn.co": "spotify.com", "spotifycdn.com": "spotify.com",
    "jtvnw.net": "twitch.tv", "ttvnw.net": "twitch.tv",
}

#: Không phải trang trẻ mở: thư viện và phông chữ dùng chung, quảng cáo, đo lường, kiểm chứng chỉ, cập nhật và đo kết nối của
#: Windows và trình duyệt. Khớp theo ranh giới nhãn, nên có thể ghi cả tên đầy đủ (`clients1.google.com` chứ không phải `google.com`).
IGNORED = (
    "gstatic.com", "googleapis.com", "googleusercontent.com", "googletagmanager.com", "google-analytics.com", "googlesyndication.com",
    "googleadservices.com", "doubleclick.net", "gvt1.com", "gvt2.com", "1e100.net", "app-measurement.com", "pki.goog",
    "clients1.google.com", "clients2.google.com", "clients3.google.com", "clients4.google.com", "clients5.google.com",
    "clients6.google.com",
    "cloudflare.com", "cloudflare-dns.com", "cloudflareinsights.com", "cloudfront.net", "akamaihd.net", "akamaized.net",
    "akamaiedge.net", "edgekey.net", "edgesuite.net", "fastly.net", "jsdelivr.net", "unpkg.com", "azureedge.net", "trafficmanager.net",
    "msftconnecttest.com", "msftncsi.com", "windowsupdate.com", "windows.com", "microsoft.com", "msedge.net", "live.net",
    "digicert.com", "lencr.org", "sectigo.com", "globalsign.com", "mozilla.net", "mozaws.net",
    "scorecardresearch.com", "hotjar.com", "criteo.com", "adnxs.com", "amazon-adsystem.com",
)

#: Các đuôi hai tầng hay gặp: "hoc.edu.vn" là tên miền cấp hai của "www.hoc.edu.vn". Giống máy chủ (`event_types.second_level`).
TWO_PART_SUFFIXES = frozenset({
    "edu.vn", "com.vn", "gov.vn", "org.vn", "net.vn", "ac.vn", "info.vn", "name.vn", "pro.vn", "biz.vn", "health.vn", "int.vn",
    "co.uk", "ac.uk", "gov.uk", "org.uk", "com.au", "edu.au", "co.jp", "ac.jp", "co.kr", "com.sg", "edu.sg", "com.cn", "edu.cn",
})


def second_level(domain: str) -> str:
    labels = domain.split(".")
    keep = 3 if len(labels) >= 3 and ".".join(labels[-2:]) in TWO_PART_SUFFIXES else 2
    return ".".join(labels[-keep:])


def site_of(name: str, ignore: Collection[str] = ()) -> str | None:
    """Trang mà một tên DNS thuộc về, hoặc None nếu đó không phải trang trẻ mở (tên cục bộ, hạ tầng, quảng cáo, máy chủ Giờ Xanh)."""
    domain = normalize(name)
    if "." not in domain or any(is_same_or_subdomain(domain, skip) for skip in (*NEVER_BLOCK_SUFFIXES, *IGNORED, *ignore)):
        return None
    site = second_level(domain)
    return OWNERS.get(site, site)


class SiteTracker:
    """Nhớ (chỉ trong bộ nhớ) lần cuối mỗi trang được hỏi DNS, theo đồng hồ đơn điệu."""

    def __init__(self, window: float = SITE_WINDOW) -> None:
        self._window = window
        self._last_seen: dict[str, float] = {}

    def seen(self, name: str, now: float, ignore: Collection[str] = ()) -> None:
        site = site_of(name, ignore)
        if site is not None:
            self._last_seen[site] = now

    def split(self, seconds: float, now: float) -> dict[str, float]:
        """Chia `seconds` đều cho các trang được hỏi trong cửa sổ gần nhất. Không có trang nào thì không tính cho trang nào."""
        self._last_seen = {site: at for site, at in self._last_seen.items() if now - at <= self._window}
        if not self._last_seen:
            return {}
        share = seconds / len(self._last_seen)
        return dict.fromkeys(self._last_seen, share)

    def forget(self) -> None:
        self._last_seen.clear()
