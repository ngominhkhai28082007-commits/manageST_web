# Giờ Xanh: web

Giao diện web của hệ thống quản lý thời gian sử dụng màn hình của trẻ em: dashboard phụ huynh, màn hình máy trẻ (mô phỏng),
đăng nhập và ghép nối. React 19, Vite, TypeScript, Tailwind v4, react-router.

## Hai cách chạy

| Lệnh | Dữ liệu | Cần máy chủ? |
|---|---|---|
| `npm run dev` | "Máy chủ giả" trong trình duyệt (`localStorage`), có dữ liệu mẫu và đồng hồ giả | Không |
| `npm run dev:api` | OGK-Server thật qua HTTP và WebSocket, gọi cùng nguồn `/api` qua proxy của Vite tới `http://127.0.0.1:8000` (đổi bằng `OGK_API_TARGET`) để cookie phiên phụ huynh đi kèm | Có: chạy `server/` trước (xem `server/README.md`) |

Mở `http://localhost:5173` (đúng là `localhost`, vì máy chủ chỉ cho phép địa chỉ này gọi API). Hai tab cạnh nhau (phụ huynh và máy trẻ)
sẽ thấy nhau: bản giả đồng bộ qua `localStorage`, bản thật đồng bộ qua máy chủ.

Các lệnh khác: `npm test` (kiểm thử), `npm run lint`, `npm run build` (hoặc `build:api`) và `npm run preview`.

## Tài liệu

- `../docs/bao-cao-web.md`: báo cáo giải thích luồng chạy, API, nơi lưu dữ liệu, kiến thức mạng, đăng nhập, SMS và OTP.
- `src/data/remote/`: kho dữ liệu nối máy chủ thật. `src/data/`: kho dữ liệu giả.
