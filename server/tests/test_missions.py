"""Nhiệm vụ có thưởng giờ (đề F1, điểm cộng): phụ huynh giao, trẻ báo xong, phụ huynh duyệt thì cộng giờ."""

from __future__ import annotations

from .helpers import enroll, register


def family(client):  # noqa: ANN001, ANN201
    return enroll(client, register(client))


def _assign(fam, title: str = "Dọn góc học tập", minutes: int = 15) -> dict:  # noqa: ANN001
    r = fam.post(f"/children/{fam.child_id}/missions", {"title": title, "minutes": minutes})
    assert r.status_code == 201, r.text
    return r.json()


def _apply_all(fam) -> None:  # noqa: ANN001
    for c in fam.dget("/commands/pending").json():
        fam.dpost(f"/commands/{c['id']}/ack", {"state": "received"})
        fam.dpost(f"/commands/{c['id']}/ack", {"state": "applied"})


def test_assign_done_approve_grants_the_bonus_through_the_usual_command(client):
    fam = family(client)
    mission = _assign(fam)
    assert [m["title"] for m in fam.dget("/missions/mine").json()] == ["Dọn góc học tập"]  # trẻ thấy ngay
    assert fam.post(f"/missions/{mission['id']}/approve").status_code == 409  # chưa báo xong thì chưa duyệt được

    done = fam.dpost(f"/missions/{mission['id']}/done")
    assert done.status_code == 200 and done.json()["status"] == "done"
    approved = fam.post(f"/missions/{mission['id']}/approve").json()
    assert approved["status"] == "approved"
    assert [c["kind"] for c in fam.dget("/commands/pending").json()] == ["grant-time"]
    _apply_all(fam)
    assert fam.get(f"/policy/{fam.child_id}").json()["bonusToday"] == 15


def test_every_step_is_in_the_childs_log_and_both_sides_see_the_same_list(client):
    fam = family(client)
    mission = _assign(fam, "Đọc 10 trang sách", 20)
    fam.dpost(f"/missions/{mission['id']}/done")
    fam.post(f"/missions/{mission['id']}/return")
    fam.dpost(f"/missions/{mission['id']}/done")
    fam.post(f"/missions/{mission['id']}/approve")
    seen = [v["action"] for v in fam.dget("/transparency").json()["parentViews"]]
    assert {"Giao nhiệm vụ", "Trả lại nhiệm vụ", "Duyệt nhiệm vụ"} <= set(seen)
    parent = fam.get("/sync/parent").json()["missions"]
    child = fam.dget("/sync/device").json()["missions"]
    assert parent == child and parent[0]["status"] == "approved"


def test_a_cancelled_mission_disappears_and_cannot_be_reported_done(client):
    fam = family(client)
    mission = _assign(fam)
    assert fam.client.delete(f"/missions/{mission['id']}", headers=fam.parent).status_code == 200
    assert fam.dget("/missions/mine").json() == []
    assert fam.dpost(f"/missions/{mission['id']}/done").status_code == 409


def test_another_family_cannot_see_or_touch_my_missions(client):
    fam = family(client)
    mission = _assign(fam)
    other = enroll(client, register(client, username="nguoi.khac", phone="0987654321"), child_name="Bé Bình")
    assert other.post(f"/missions/{mission['id']}/approve").status_code == 404
    assert other.dpost(f"/missions/{mission['id']}/done").status_code == 404
    assert other.post(f"/children/{fam.child_id}/missions", {"title": "x", "minutes": 10}).status_code == 404


def test_titles_are_checked_and_stored_encrypted(client, app):
    fam = family(client)
    assert fam.post(f"/children/{fam.child_id}/missions", {"title": "  ", "minutes": 10}).status_code == 422
    assert fam.post(f"/children/{fam.child_id}/missions", {"title": "Rửa bát", "minutes": 500}).status_code == 422
    _assign(fam, "Rửa bát")
    with app.state.ctx.session_factory() as db:
        raw = db.connection().exec_driver_sql("SELECT title FROM missions").scalar()
    assert raw.startswith("enc1:") and "Rửa" not in raw


def test_deleting_all_data_also_deletes_missions(client):
    fam = family(client)
    _assign(fam)
    assert fam.client.delete(f"/children/{fam.child_id}/data", headers=fam.parent).status_code in (200, 202, 204)
    assert fam.get("/sync/parent").json()["missions"] == []
