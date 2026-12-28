# Kết quả kiểm thử

Test nằm cạnh từng phần của mã, không gom về một thư mục `/tests`. Thư mục này chứa **ảnh chụp** và **nhật ký** của lần chạy thật để nộp kèm.

| Phần | Test nằm ở | Số test | Ảnh chụp | Nhật ký đầy đủ |
|---|---|---|---|---|
| Web (dashboard) | `web/src/**/*.test.ts(x)` | 220 (Vitest) | `anh/anh-chup-web.png` | `web.txt` |
| Máy chủ | `server/tests/` | 207 (pytest) | `anh/anh-chup-server.png` | `server.txt` |
| Agent | `agent/tests/` | 413 (pytest), trong đó 22 kịch bản tích hợp e2e với máy chủ thật (`test_e2e.py`) | `anh/anh-chup-agent.png` | `agent.txt` |
| **Tổng** | | **840**, không test nào lỗi | | |

Ảnh chụp và nhật ký được tạo ngày 27/11/2026 trên Windows 11, nhánh `docs/hoan-tat-nop-bai`, commit `7654161`. Dòng cuối mỗi ảnh ghi giờ chạy, nhánh và commit.

**Từ đó đến nay có thêm test.** Chạy lại ngày 27/12/2026 trên mã của commit `99b3379`: web 229, máy chủ 227, agent 438 (25 kịch bản e2e), tổng **894**, không test nào lỗi. Ảnh và nhật ký ở đây vẫn là của ngày 27/11, chưa chụp lại.

## Chạy lại

```powershell
cd web;    npm test
cd server; .venv\Scripts\python.exe -m pytest
cd agent;  .venv\Scripts\python.exe -m pytest
```

Agent cần cài thêm gói máy chủ để chạy được các kịch bản e2e: `uv pip install --python .venv\Scripts\python.exe -e ..\server` (xem `agent/README.md`). Không cài thì các kịch bản này bị bỏ qua. Nếu dịch vụ `GioXanhAgent` đang chạy và giữ cổng 53, 3 test DNS proxy cũng bị bỏ qua.
