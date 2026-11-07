"""WebSocket /ws/agent: kênh giữ mở để đẩy lệnh gấp xuống agent mà không phải chờ heartbeat 60 giây.

Agent kết nối kèm token thiết bị (header Authorization hoặc ?token=). Server chỉ gửi tin dạng {"type": "command", ...}
báo "có lệnh mới", agent sẽ gọi GET /commands/pending để lấy nội dung. Làm vậy thì kênh này chỉ là chuông báo,
mọi dữ liệu và mọi xác nhận vẫn đi qua HTTPS có kiểm tra quyền như thường."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from ..context import AppContext
from ..db import session_scope
from ..models import Device
from ..security import hash_secret

router = APIRouter()


@router.websocket("/ws/agent")
async def agent_socket(websocket: WebSocket) -> None:
    ctx: AppContext = websocket.app.state.ctx
    header = websocket.headers.get("authorization", "")
    token = header.split(" ", 1)[1].strip() if header.lower().startswith("bearer ") else websocket.query_params.get("token", "")

    device_id: str | None = None
    if token.startswith("ogk_"):
        for db in session_scope(ctx.session_factory):
            device = db.scalars(select(Device).where(Device.token_hash == hash_secret(token))).first()
            # Thiết bị đã thu hồi / gỡ không được giữ kênh: app phải ngừng hẳn.
            if device is not None and device.status in ("online", "offline"):
                device_id = device.id
    if device_id is None:
        await websocket.close(code=4401)
        return

    await ctx.ws.connect(device_id, websocket)
    try:
        while True:
            message = await websocket.receive_text()
            if message == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
    finally:
        await ctx.ws.disconnect(device_id, websocket)
