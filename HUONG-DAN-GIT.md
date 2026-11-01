# Hướng dẫn Git & GitHub cho nhóm

Tài liệu này giải thích **code đi từ máy bạn lên GitHub như thế nào** và các bước cần làm mỗi khi
thêm một tính năng. Đọc phần 1–2 để hiểu cách vận hành, phần 3 là các lệnh dùng hằng ngày.

Repo: <https://github.com/ngominhkhai28082007-commits/manageST_web>

---

## 1. Bức tranh tổng thể

Hãy hình dung dự án như một **cuốn sổ chung** của cả nhóm:

| Khái niệm | Nghĩa là gì | Ví dụ đời thường |
|---|---|---|
| **Repo trên máy** (local) | Bản sao đầy đủ của dự án nằm trên máy bạn | Bản photo cuốn sổ bạn mang về nhà |
| **GitHub** (remote, tên `origin`) | Bản gốc trên mạng, cả nhóm cùng nhìn vào | Cuốn sổ gốc để trên lớp |
| **Commit** | Một lần "chụp ảnh" lại các thay đổi, kèm lời ghi chú | Viết xong một đoạn thì ký tên + ghi ngày |
| **Nhánh** (branch) | Một dòng làm việc riêng, không ảnh hưởng bản chính | Viết nháp ra giấy riêng trước khi chép vào sổ |
| **Push** | Đẩy các commit trên máy lên GitHub | Mang bản nháp lên lớp |
| **Pull** | Kéo thay đổi mới nhất từ GitHub về máy | Chép lại những gì bạn khác đã thêm vào sổ |
| **Pull Request (PR)** | Đề nghị gộp một nhánh vào `main`, để cả nhóm xem trước | Đưa bản nháp cho cả nhóm duyệt trước khi chép vào sổ gốc |

Dữ liệu đi theo đường:

```
Thư mục làm việc ──git add──▶ Vùng chờ (staging) ──git commit──▶ Repo trên máy ──git push──▶ GitHub
                                                                        ◀──git pull──
```

- `git add` chọn **file nào** sẽ vào lần chụp tới (chưa chụp).
- `git commit` mới thật sự **chụp**, chỉ nằm trên máy bạn.
- `git push` mới đưa lên GitHub. **Chưa push thì người khác chưa thấy**, và nếu hỏng máy là mất.

---

## 2. Quy ước nhánh của dự án

Chỉ có 2 kiểu nhánh:

- **`main`**: code chạy ổn, sẵn sàng nộp / đánh giá. **Không ai commit thẳng vào `main`.**
- **`feature/ten-tinh-nang`**: mỗi tính năng hoặc bài sửa là một nhánh tách ra từ `main`.
  Ví dụ: `feature/bo-sung-wireframe-tu-pdf`, `feature/man-hinh-dang-nhap`.

Vòng đời một nhánh:

```mermaid
gitGraph
  commit id: "main"
  branch feature/man-hinh-dang-nhap
  commit id: "docs: add sign-in wireframe"
  commit id: "docs: add error state"
  checkout main
  merge feature/man-hinh-dang-nhap id: "Squash and merge"
  commit id: "nhánh tiếp theo..."
```

Vì sao làm vậy? `main` luôn là bản "sạch". Bạn có làm hỏng gì trên nhánh của mình thì `main`
vẫn không sao, và cả nhóm chỉ nhận thay đổi sau khi đã xem qua PR.

---

## 3. Các bước cho một tính năng (làm theo thứ tự)

### Bước 1 — Lấy bản mới nhất và tạo nhánh

```bash
git checkout main           # chuyển về nhánh main
git pull                    # kéo thay đổi mới nhất của cả nhóm
git checkout -b feature/ten-tinh-nang   # tạo nhánh mới từ main và chuyển sang nó
```

> Quên `git pull` thì nhánh mới được tạo từ bản cũ, dễ bị xung đột (conflict) về sau.

### Bước 2 — Làm việc và commit từng phần nhỏ

```bash
git status                  # xem file nào đã sửa (M), file mới chưa theo dõi (??)
git diff                    # xem chi tiết đã sửa dòng nào
git add duong/dan/file      # chọn đúng file thuộc phần việc này
git commit -m "docs: add sign-up wireframe"
```

**Định dạng commit:** `<loại>: <mô tả ngắn>` (viết tiếng Anh, thể mệnh lệnh)

| Loại | Dùng khi | Ví dụ |
|---|---|---|
| `feat` | Thêm tính năng mới | `feat: add login form validation` |
| `fix` | Sửa lỗi | `fix: keep phone number after failed sign-up` |
| `docs` | Tài liệu, wireframe | `docs: add password reset wireframes` |

**Chia nhỏ commit:** xong một ý (một màn hình, một hàm) thì commit một lần.
Không dồn cả tuần vào một commit, vì khi có lỗi sẽ không biết nó bắt đầu từ đâu.

**Trước mỗi commit, kiểm tra `git status`:**

- Không `git add .` một cách mù quáng; chỉ thêm file thuộc phần việc đang làm.
- **Tuyệt đối không commit** `.env`, khóa API, mật khẩu, thông tin đăng nhập.
- File tham khảo của bên thứ ba đã nằm trong `.gitignore`; đừng dùng `-f` để ép thêm vào.

### Bước 3 — Push lên GitHub

```bash
git push -u origin feature/ten-tinh-nang   # lần đầu push nhánh này
git push                                    # các lần sau
```

Push khi nào:

- **Cuối buổi / cuối ngày**: để sao lưu, kể cả khi chưa xong.
- **Trước khi mở PR**: code phải chạy được (ít nhất không lỗi cú pháp).

### Bước 4 — Mở Pull Request

1. Vào trang repo trên GitHub, bấm **Compare & pull request** (hoặc tab *Pull requests → New*).
2. Chọn **base: `main`** ← **compare: `feature/ten-tinh-nang`**.
3. Viết tiêu đề và mô tả: làm gì, vì sao, cách kiểm tra.
4. Mở tab **Files changed**, tự đọc lại toàn bộ diff:
   có file thừa không? có file bí mật không? có dòng debug quên xóa không?

### Bước 5 — Gộp vào `main`

1. Khi PR ổn, bấm mũi tên cạnh nút merge và chọn **Squash and merge**.
   Mọi commit nhỏ trên nhánh sẽ được gộp thành **một commit** trên `main`, giúp lịch sử `main` gọn:
   mỗi dòng là một tính năng.
2. Bấm **Delete branch** trên GitHub.
3. Dọn trên máy:

```bash
git checkout main
git pull
git branch -D feature/ten-tinh-nang   # -D vì sau khi squash, git không nhận ra nhánh đã được gộp
```

---

## 4. Lỗi thường gặp

| Tình huống | Vì sao | Cách xử lý |
|---|---|---|
| `push` bị từ chối (`rejected ... fetch first`) | Trên GitHub có commit mà máy bạn chưa có | `git pull` rồi `push` lại |
| Lỡ sửa code khi đang ở `main` (chưa commit) | Quên tạo nhánh | `git checkout -b feature/...`; các thay đổi chưa commit sẽ đi theo sang nhánh mới |
| Lỡ `git add` nhầm file | Chưa commit thì vẫn gỡ được | `git restore --staged ten-file` |
| Viết sai message của commit vừa tạo (chưa push) | — | `git commit --amend -m "message đúng"` |
| Conflict khi `pull` hoặc merge | Hai người sửa cùng một chỗ | Mở file, tìm các dấu `<<<<<<<` `=======` `>>>>>>>`, giữ lại nội dung đúng, xóa các dấu đó rồi `git add` + `git commit` |
| Lỡ commit file bí mật | — | Báo nhóm ngay, **đổi khóa/mật khẩu đó**. Xóa file ở commit sau là chưa đủ vì nó vẫn còn trong lịch sử |

---

## 5. Tóm tắt một dòng

`pull main` → `tạo feature/...` → `sửa` → `status` → `add` → `commit` (lặp lại) → `push` → `mở PR` → `tự đọc diff` → `Squash and merge` → `xóa nhánh`.
