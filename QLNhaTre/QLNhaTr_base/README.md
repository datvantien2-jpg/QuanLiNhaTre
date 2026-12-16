# Mầm Xanh - Web quản lí nhà trẻ (Flask starter)

## 1. Yêu cầu
- Python 3.10 trở lên (khuyến nghị Python 3.11/3.12).
- PyCharm hoặc terminal.
- Có Internet lần đầu nếu muốn tải Flask và dùng font Google Nunito; font hệ thống vẫn hiển thị nếu mất mạng.

## 2. Cài đặt và chạy trên Windows
Mở Terminal trong thư mục dự án, chạy lần lượt:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python main.py
```

Nếu máy dùng lệnh `py` thay cho `python`, thay `python` bằng `py` ở các lệnh trên.

Mở trình duyệt tại: http://127.0.0.1:5000

## 3. Cấu trúc thư mục

```text
QLNhaTre/
├── .venv/                  # Môi trường ảo, được tạo trên máy bạn
├── app.py                  # Flask app, routes, đăng nhập/đăng ký, SQLite
├── main.py                 # File chạy ứng dụng
├── requirements.txt        # Thư viện cần cài
├── nha_tre.db              # Tự tạo khi chạy lần đầu
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── feature.html
│   └── 404.html
└── static/
    └── css/
        └── style.css
```

## 4. Chức năng hiện có
- Trang chủ với 6 nhóm chức năng theo sơ đồ use case.
- Đăng ký tài khoản, đăng nhập, đăng xuất.
- Mật khẩu được băm trước khi lưu; dữ liệu tài khoản lưu trong SQLite.
- Các phân hệ yêu cầu đăng nhập và hiện trang khung để phát triển tiếp.

## 5. Lưu ý phát triển tiếp
- Tài khoản đăng ký mới hiện có vai trò mặc định là `Giáo viên`.
- Chưa có phân quyền Quản trị viên, quản lí trẻ/lớp, học phí, sức khỏe hoặc báo cáo thực tế; các trang phân hệ hiện là trang placeholder.
- Trước khi triển khai thật, hãy đặt `SECRET_KEY` bằng biến môi trường riêng, thêm CSRF protection, kiểm tra phân quyền ở từng route và không bật `debug=True` trên máy chủ công khai.
- Để xóa dữ liệu thử nghiệm và tạo lại cơ sở dữ liệu, dừng ứng dụng rồi xóa file `nha_tre.db`; file sẽ được tạo lại khi chạy app.
