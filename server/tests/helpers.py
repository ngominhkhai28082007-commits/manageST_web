"""Các bước dựng sẵn cho test: đăng ký phụ huynh, ghép nối một máy trẻ trọn luồng, gửi sự kiện."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi.testclient import TestClient


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@dataclass
class Family:
    client: TestClient
    parent: dict[str, str]
    child_id: str
    device_id: str
    device: dict[str, str]
    #: Token truy cập 15 phút của thiết bị (đề F5.4), dùng cho mọi API và kênh chuông.
    device_token: str
    #: Token làm mới: chỉ để xin token truy cập mới (POST /enroll/refresh).
    refresh_token: str = ""

    def get(self, path: str, **kw):  # noqa: ANN003, ANN201
        return self.client.get(path, headers=self.parent, **kw)

    def post(self, path: str, json=None, **kw):  # noqa: ANN001, ANN003, ANN201
        return self.client.post(path, headers=self.parent, json=json, **kw)

    def put(self, path: str, json=None):  # noqa: ANN001, ANN201
        return self.client.put(path, headers=self.parent, json=json)

    def dget(self, path: str, **kw):  # noqa: ANN003, ANN201
        return self.client.get(path, headers=self.device, **kw)

    def dpost(self, path: str, json=None):  # noqa: ANN001, ANN201
        return self.client.post(path, headers=self.device, json=json)


def register(client: TestClient, username: str = "an.me", phone: str = "0912345678", password: str = "matkhau123") -> dict[str, str]:
    r = client.post("/auth/register", json={"phone": phone, "username": username, "password": password})
    assert r.status_code == 201, r.text
    return bearer(r.json()["token"])


def enroll(
    client: TestClient,
    parent: dict[str, str],
    *,
    child_name: str = "Bé An",
    birth_year: int = 2015,
    device_name: str = "Máy tính của An",
) -> Family:
    """Phụ huynh tạo mã, trẻ nhập mã rồi đồng ý: trả về mọi thứ cần để thử tiếp."""
    r = client.post(
        "/enroll/start",
        headers=parent,
        json={"childName": child_name, "birthYear": birth_year, "deviceName": device_name, "os": "Windows 11", "parentAgrees": True},
    )
    assert r.status_code == 201, r.text
    pairing = r.json()
    claim = client.post("/enroll/claim", json={"code": pairing["code"]})
    assert claim.status_code == 200, claim.text
    consent = client.post("/enroll/consent", json={"claimToken": claim.json()["claimToken"], "agree": True})
    assert consent.status_code == 200, consent.text
    tokens = consent.json()
    return Family(client, parent, pairing["childId"], pairing["deviceId"], bearer(tokens["accessToken"]), tokens["accessToken"], tokens["refreshToken"])


def add_device(fam: Family, device_name: str = "Laptop của An") -> dict[str, str]:
    """Ghép thêm một máy cho cùng trẻ: trả về header token của máy mới."""
    r = fam.post("/enroll/start", {"childId": fam.child_id, "deviceName": device_name, "os": "Windows 11", "parentAgrees": True})
    assert r.status_code == 201, r.text
    claim = fam.client.post("/enroll/claim", json={"code": r.json()["code"]}).json()
    consent = fam.client.post("/enroll/consent", json={"claimToken": claim["claimToken"], "agree": True})
    assert consent.status_code == 200, consent.text
    return bearer(consent.json()["accessToken"])


def event(event_id: str, kind: str, name: str, minutes: int, at: str) -> dict:
    return {"clientEventId": event_id, "at": at, "kind": kind, "name": name, "minutes": minutes}


def full_policy(**overrides) -> dict:  # noqa: ANN003
    """Chính sách hợp lệ đầy đủ, dùng làm nền để sửa từng phần trong test."""
    base = {
        "quotaMode": "per-day",
        "dailyQuota": {"T2": 240, "T3": 240, "T4": 240, "T5": 240, "T6": 240, "T7": 300, "CN": 300},
        "reminderMinutes": 10,
        "schedules": [{"id": "sch-sleep", "name": "Giờ ngủ", "kind": "lock", "from": "21:00", "to": "07:00", "days": ["T2", "T3", "T4", "T5", "CN"]}],
        "apps": [
            {"id": "app-game-a", "name": "Trò chơi A", "group": "Trò chơi", "rule": "limit", "limitMinutes": 60},
            {"id": "app-learn", "name": "Học trực tuyến", "group": "Học tập", "rule": "allow"},
        ],
        "domainMode": "blocklist",
        "domains": ["game-online.example"],
        "categoryRules": {"giao_duc": "allow", "giai_tri": "allow", "mang_xa_hoi": "block", "tro_choi": "allow", "khong_phu_hop_lua_tuoi": "block", "chua_phan_loai": "allow"},
        "allowDomains": [],
        "notifyNewApps": True,
    }
    base.update(overrides)
    return base
