"""Thời gian dùng từng trang web ước lượng từ DNS (D6, đề F3.2)."""

from __future__ import annotations

import pytest

from ogk_agent.web_time import SITE_WINDOW, SiteTracker, site_of


@pytest.mark.parametrize(
    ("name", "site"),
    [
        ("www.khanacademy.org", "khanacademy.org"),
        ("WWW.Lop5.Hoc.Edu.Vn.", "hoc.edu.vn"),  # đuôi hai tầng: giống máy chủ
        ("rr3---sn-8qj-i5oe.googlevideo.com", "youtube.com"),  # video của YouTube tính cho YouTube
        ("i.ytimg.com", "youtube.com"),
        ("scontent.xx.fbcdn.net", "facebook.com"),
        ("scholar.google.com", "google.com"),
    ],
)
def test_a_dns_name_counts_for_the_site_the_child_is_on(name: str, site: str) -> None:
    assert site_of(name) == site


@pytest.mark.parametrize(
    "name",
    ["fonts.gstatic.com", "securepubads.g.doubleclick.net", "clients2.google.com", "ctldl.windowsupdate.com",
     "www.msftconnecttest.com", "1.0.168.192.in-addr.arpa", "may-in-nha", "printer.local", ""],
)
def test_ads_infrastructure_and_local_names_are_not_sites(name: str) -> None:
    assert site_of(name) is None


def test_the_agents_own_server_is_not_a_site() -> None:
    assert site_of("api.gioxanh.example", ignore=("api.gioxanh.example",)) is None


def test_browser_time_is_split_evenly_between_the_sites_asked_for_recently() -> None:
    sites = SiteTracker()
    assert sites.split(3, now=0) == {}  # chưa trang nào: không tính cho ai
    sites.seen("www.youtube.com", 0)
    sites.seen("i.ytimg.com", 1)  # cùng YouTube: vẫn một trang
    assert sites.split(3, now=2) == {"youtube.com": 3}
    sites.seen("vi.wikipedia.org", 10)
    assert sites.split(3, now=11) == {"youtube.com": 1.5, "wikipedia.org": 1.5}


def test_a_site_not_asked_for_in_the_window_stops_getting_time() -> None:
    sites = SiteTracker()
    sites.seen("www.youtube.com", 0)
    sites.seen("vi.wikipedia.org", 100)
    assert sites.split(3, now=SITE_WINDOW + 50) == {"wikipedia.org": 3}
    sites.forget()
    assert sites.split(3, now=SITE_WINDOW + 51) == {}
