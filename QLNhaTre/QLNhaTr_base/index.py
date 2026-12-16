from flask import render_template, request, redirect, flash, url_for
from flask_login import login_user, logout_user, login_required

from QLNhaTr_base import app, login
from QLNhaTr_base import dao
from QLNhaTr_base.models import User

# Các chức năng trên trang chủ
FEATURES = [
    {
        "title": "Quản lí trẻ",
        "description": "Thêm, tra cứu, cập nhật và quản lí hồ sơ trẻ.",
        "icon": "👧",
        "color": "blue",
        "items": ["Thêm trẻ", "Tra cứu trẻ", "Sửa thông tin trẻ", "Xóa dữ liệu trẻ"],
        "slug": "quan-li-tre"
    },
    {
        "title": "Lập danh sách lớp",
        "description": "Sắp xếp trẻ vào lớp và theo dõi sĩ số.",
        "icon": "📚",
        "color": "orange",
        "items": ["Thêm trẻ vào lớp", "Xóa trẻ khỏi lớp"],
        "slug": "danh-sach-lop"
    },
    {
        "title": "Quản lí học phí",
        "description": "Theo dõi học phí, tiền ăn và các khoản thu.",
        "icon": "💳",
        "color": "blue",
        "items": ["Đóng học phí", "Xuất hóa đơn", "Tạo mã chuyển khoản"],
        "slug": "hoc-phi"
    },
    {
        "title": "Ghi nhận sức khỏe",
        "description": "Ghi nhận tình trạng sức khỏe hằng ngày của trẻ.",
        "icon": "🩺",
        "color": "orange",
        "items": ["Cân nặng", "Nhiệt độ", "Ghi chú sức khỏe", "Thông báo"],
        "slug": "suc-khoe"
    },
    {
        "title": "Thống kê, báo cáo",
        "description": "Tổng hợp sĩ số, giới tính và tình hình thu phí.",
        "icon": "📊",
        "color": "blue",
        "items": ["Thống kê tổng thu", "Thống kê sĩ số lớp", "Thống kê nam, nữ"],
        "slug": "thong-ke"
    },
    {
        "title": "Thay đổi quy định",
        "description": "Cập nhật các quy định áp dụng trong nhà trẻ.",
        "icon": "⚙️",
        "color": "orange",
        "items": ["Học phí", "Tiền ăn", "Giới hạn sĩ số lớp"],
        "slug": "quy-dinh"
    }
]


@app.route("/")
def index():
    return render_template('index.html', features=FEATURES)


# Hiển thị giao diện đăng nhập
@app.route('/login')
def login_view():
    return render_template('login.html')


# Xử lý đăng nhập
@app.route('/login', methods=['post'])
def login_process():
    username = request.form.get('username')
    password = request.form.get('password')

    user = dao.authenticate(username, password)

    if user:
        login_user(user)

        flash('Đăng nhập thành công!', 'success')

        next_url = request.args.get('next')

        if next_url and next_url.startswith('/') and not next_url.startswith('//'):
            return redirect(next_url)

        return redirect(url_for('index'))

    flash('Tên đăng nhập hoặc mật khẩu không chính xác!', 'error')

    return redirect(url_for('login_view'))


# Hiển thị giao diện đăng ký
@app.route('/register')
def register_view():
    return render_template('register.html')


# Xử lý đăng ký
@app.route('/register', methods=['post'])
def register_process():
    full_name = request.form.get('full_name', '').strip()
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    confirm = request.form.get('confirm_password', '')

    if not full_name or not username or not password:
        flash('Vui lòng nhập đầy đủ thông tin!', 'error')

    elif len(password) < 6:
        flash('Mật khẩu phải có ít nhất 6 ký tự!', 'error')

    elif password != confirm:
        flash('Mật khẩu xác nhận không khớp!', 'error')

    elif User.query.filter_by(username=username).first():
        flash('Tên đăng nhập đã tồn tại!', 'error')

    else:
        dao.add_user(full_name, username, password)

        flash('Đăng ký thành công!', 'success')

        return redirect(url_for('login_view'))

    return redirect(url_for('register_view'))


# Đăng xuất
@app.route('/logout', methods=['post'])
@login_required
def logout_view():
    logout_user()

    flash('Bạn đã đăng xuất!', 'success')

    return redirect(url_for('index'))


# Trang chức năng
@app.route('/feature/<slug>')
@login_required
def feature(slug):
    selected = next(
        (item for item in FEATURES if item['slug'] == slug),
        None
    )

    if selected is None:
        return render_template('404.html'), 404

    return render_template('feature.html', feature=selected)


# Quản lí người dùng đăng nhập
@login.user_loader
def load_user(user_id):
    return dao.get_user_by_id(user_id)