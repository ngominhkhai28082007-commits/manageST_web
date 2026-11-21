"""WebSocket /ws/agent: kênh giữ mở để đẩy lệnh gấp xuống agent mà không phải chờ heartbeat 60 giây.

Agent kết nối kèm token truy cập 15 phút của thiết bị (header Authorization hoặc ?token=). Server chỉ gửi tin dạng {"type": "command", ...}
báo "có lệnh mới", agent sẽ gọi GET /commands/pending để lấy nội dung. Làm vậy thì kênh này chỉ là chuông báo,
mọi dữ liệu và mọi xác nhận vẫn đi qua HTTPS có kiểm tra quyền như thường."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..context import AppContext
from ..db import session_scope
from ..deps import ACTIVE, device_for_access_token

router = APIRouter()


@router.websocket("/ws/agent")
async def agent_socket(websocket: WebSocket) -> None:
    ctx: AppContext = websocket.app.state.ctx
    header = websocket.headers.get("authorization", "")
    token = header.split(" ", 1)[1].strip() if header.lower().startswith("bearer ") else websocket.query_params.get("token", "")

    device_id: str | None = None
    for db in session_scope(ctx.session_factory):
        device = device_for_access_token(db, ctx, token)  # token truy cập 15 phút, như mọi API của thiết bị
        # Thiết bị đã thu hồi / gỡ không được giữ kênh: app phải ngừng hẳn.
        if device is not None and device.status in ACTIVE:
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
