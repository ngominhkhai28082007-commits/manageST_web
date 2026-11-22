"""Xuất báo cáo (đề F3.6): mỗi lần phụ huynh tải về đều để lại dấu vết mà trẻ thấy được."""

from __future__ import annotations

from .helpers import enroll, register


def test_exporting_a_report_is_logged_and_the_child_sees_it(client) -> None:  # noqa: ANN001
    fam = enroll(client, register(client))
    assert fam.post(f"/reports/{fam.child_id}/export", params={"range": 30, "format": "pdf"}).status_code == 204
    rows = fam.get("/audit", params={"childId": fam.child_id, "pageSize": 50}).json()["items"]
    assert any(r["action"] == "Xuất báo cáo" and r["detail"] == "Bé An · 30 ngày · PDF" for r in rows)
    seen = fam.dget("/transparency").json()
    assert "Xuất báo cáo" in str(seen)  # Màn hình minh bạch của trẻ có dòng này


def test_only_the_childs_own_parent_can_export_and_the_format_is_checked(client) -> None:  # noqa: ANN001
    fam = enroll(client, register(client))
    other = register(client, username="binh.bo", phone="0912345679")
    assert client.post(f"/reports/{fam.child_id}/export", headers=other).status_code == 404
    assert fam.post(f"/reports/{fam.child_id}/export", params={"format": "docx"}).status_code == 422
