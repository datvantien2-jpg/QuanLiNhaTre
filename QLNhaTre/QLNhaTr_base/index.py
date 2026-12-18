from flask import render_template, request, redirect, flash, url_for
from flask_login import login_user, logout_user, login_required, current_user
from datetime import datetime
from QLNhaTr_base import app, login
from QLNhaTr_base import dao
from QLNhaTr_base.models import User, TrangThaiHoaDonEnum

from flask_login import login_user, logout_user, login_required

FEATURES = [
    {
        "title": "Quản lí trẻ",
        "description": "Thêm, tra cứu, cập nhật và quản lí hồ sơ trẻ.",
        "icon": "👧",
        "color": "blue",
        "slug": "quan-li-tre"
    },
    {
        "title": "Lập danh sách lớp",
        "description": "Sắp xếp trẻ vào lớp và theo dõi sĩ số.",
        "icon": "📚",
        "color": "orange",
        "slug": "danh-sach-lop"
    },
    {
        "title": "Quản lí học phí",
        "description": "Theo dõi học phí, tiền ăn và các khoản thu.",
        "icon": "💳",
        "color": "blue",
        "slug": "hoc-phi"
    },
    {
        "title": "Ghi nhận sức khỏe",
        "description": "Ghi nhận tình trạng sức khỏe hằng ngày của trẻ.",
        "icon": "🩺",
        "color": "orange",
        "slug": "suc-khoe"
    },
    {
        "title": "Thống kê, báo cáo",
        "description": "Tổng hợp sĩ số, giới tính và tình hình thu phí.",
        "icon": "📊",
        "color": "blue",
        "slug": "thong-ke"
    },
    {
        "title": "Thay đổi quy định",
        "description": "Cập nhật các quy định áp dụng trong nhà trẻ.",
        "icon": "⚙️",
        "color": "orange",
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

    u = dao.authenticate(username=username, password=password)
    next = request.args.get('next')

    if u:
        login_user(user=u)
        if next:
            return redirect(next)
        return redirect(url_for('index'))
    else:
        flash('Thông tin đăng nhập không hợp lệ! Vui lòng kiểm tra lại!', 'danger')

    return redirect('/login') #if next else redirect('/admin')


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
        return redirect(url_for('register_view'))

    if not password or not confirm or password != confirm:
        flash('Mật khẩu KHÔNG khớp!', 'danger')
    elif len(password) < 3:
        flash('Mật khẩu phải có ít nhất 3 ký tự!', 'error')
    elif dao.check_existing_username(username=username):
        flash(f'Username {username} đã tồn tại!', 'danger')
    else:
        data = request.form.copy()
        del data['confirm_password']
        avatar = request.files.get('avatar')

        try:
            dao.add_user(**data, avatar=avatar)
        except Exception as ex:
            flash(f'Đăng ký tài khoản thất bại, lý do: f{str(ex)}')
        else:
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

    # Khi bấm vào "Quản lí trẻ" sẽ chuyển sang trang quản lí trẻ
    if slug == 'quan-li-tre':
        return redirect(url_for('quan_li_tre'))
    # Khi bấm vào "Quản lí học phí" sẽ chuyển sang trang quản lí học phí
    if slug == 'hoc-phi':
        return redirect(url_for('quan_li_hoc_phi'))

    return render_template('feature.html', feature=selected)

@app.route('/quan-li-tre')
@login_required
def quan_li_tre():
    kw = request.args.get('kw', '').strip()
    ds_tre = dao.get_all_tre(kw=kw)
    return render_template('quan_li_tre.html', ds_tre=ds_tre, kw=kw)

@app.route('/quan-li-tre/them', methods=['POST'])
@login_required
def them_tre():
    ho_ten = request.form.get('ho_ten', '').strip()
    ngay_sinh = request.form.get('ngay_sinh', '').strip()
    gioi_tinh = request.form.get('gioi_tinh', '').strip()
    dia_chi = request.form.get('dia_chi', '').strip()

    if not ho_ten or not ngay_sinh or not gioi_tinh:
        flash('Vui lòng nhập đầy đủ họ tên, ngày sinh và giới tính!', 'error')
    else:
        try:
            dao.add_tre(ho_ten, ngay_sinh, gioi_tinh, dia_chi)
            flash(f'Đã thêm bé {ho_ten} thành công!', 'success')
        except Exception as ex:
            flash(f'Thêm trẻ thất bại: {str(ex)}', 'error')

    return redirect(url_for('quan_li_tre'))


@app.route('/quan-li-tre/sua/<int:tre_id>', methods=['GET', 'POST'])
@login_required
def sua_tre(tre_id):
    tre = dao.get_tre_by_id(tre_id)
    if tre is None:
        return render_template('404.html'), 404

    if request.method == 'POST':
        ho_ten = request.form.get('ho_ten', '').strip()
        ngay_sinh = request.form.get('ngay_sinh', '').strip()
        gioi_tinh = request.form.get('gioi_tinh', '').strip()
        dia_chi = request.form.get('dia_chi', '').strip()

        if not ho_ten or not ngay_sinh or not gioi_tinh:
            flash('Vui lòng nhập đầy đủ thông tin bắt buộc!', 'error')
        else:
            try:
                dao.update_tre(tre_id, ho_ten, ngay_sinh, gioi_tinh, dia_chi)
                flash(f'Đã cập nhật thông tin bé {ho_ten}!', 'success')
                return redirect(url_for('quan_li_tre'))
            except Exception as ex:
                flash(f'Cập nhật thất bại: {str(ex)}', 'error')

    return render_template('sua_tre.html', tre=tre)

@app.route('/quan-li-tre/xoa/<int:tre_id>', methods=['POST'])
@login_required
def xoa_tre(tre_id):
    try:
        if dao.delete_tre(tre_id):
            flash('Đã xóa hồ sơ trẻ!', 'success')
        else:
            flash('Không tìm thấy hồ sơ trẻ cần xóa.', 'error')
    except Exception as ex:
        flash(f'Xóa thất bại: {str(ex)}', 'error')

    return redirect(url_for('quan_li_tre'))

# Quản lí người dùng đăng nhập
@login.user_loader
def load_user(user_id):
    return dao.get_user_by_id(user_id)

@app.route('/quan-li-hoc-phi')
@login_required
def quan_li_hoc_phi():
    kw = request.args.get('kw')
    thang = request.args.get('thang')
    nam = request.args.get('nam')
    trang_thai = request.args.get('trang_thai')

    ds_hoc_phi = dao.get_ds_hoc_phi(kw=kw, thang=thang, nam=nam, trang_thai=trang_thai)
    quy_dinh = dao.get_quy_dinh_hien_tai()

    return render_template(
        'hoc_phi.html',
        ds_hoc_phi=ds_hoc_phi,
        quy_dinh=quy_dinh,
        TrangThaiHoaDonEnum=TrangThaiHoaDonEnum,
        current_month=datetime.now().month,
        current_year=datetime.now().year
    )
@app.route('/quan-li-hoc-phi/tao-thang', methods=['POST'])
@login_required
def tao_hoc_phi_thang_view():
    thang = request.form.get('thang')
    nam = request.form.get('nam')

    if thang and nam:
        so_luong = dao.tao_hoc_phi_thang(thang, nam)
        if so_luong > 0:
            flash(f'Đã tạo thành công {so_luong} phiếu học phí tháng {thang}/{nam}!', 'success')
        else:
            flash(f'Tất cả trẻ đều đã có học phí tháng {thang}/{nam} rồi.', 'info')
    else:
        flash('Vui lòng chọn đầy đủ tháng và năm!', 'warning')

    return redirect(url_for('quan_li_hoc_phi'))
@app.route('/quan-li-hoc-phi/cap-nhat-quy-dinh', methods=['POST'])
@login_required
def cap_nhat_quy_dinh_view():
    hoc_phi = request.form.get('hoc_phi')
    tien_an = request.form.get('tien_an')

    if hoc_phi and tien_an:
        try:
            dao.cap_nhat_quy_dinh(hoc_phi, tien_an)
            flash('Đã cập nhật mức học phí và tiền ăn mới!', 'success')
        except Exception as ex:
            flash(f'Lỗi cập nhật: {str(ex)}', 'danger')
    else:
        flash('Vui lòng nhập đầy đủ mức học phí và tiền ăn!', 'warning')

    return redirect(url_for('quan_li_hoc_phi'))
@app.route('/hoc-phi/thanh-toan/<int:hoa_don_id>', methods=['GET', 'POST'])
@login_required
def thanh_toan_hoc_phi(hoa_don_id):
    hd = dao.get_hoa_don_by_id(hoa_don_id)
    if not hd:
        flash('Không tìm thấy hóa đơn!', 'danger')
        return redirect(url_for('quan_li_hoc_phi'))

    # Nếu người dùng bấm nút "Xác nhận đã đóng"
    if request.method == 'POST':
        dao.xac_nhan_dong_hoc_phi(hd.id, current_user.id)
        flash('Xác nhận đóng học phí thành công!', 'success')
        return redirect(url_for('xuat_hoa_don', hoa_don_id=hd.id))

    # Tạo link ảnh mã QR chuyển khoản tự động bằng VietQR (miễn phí, không cần cài thêm thư viện)
    # Bạn thay ngân hàng và số tài khoản thật/giả định của trường vào đây:
    bank_id = 'VCB'                 # Ví dụ: VCB, MB, TCB, BIDV...
    account_no = '1234567890'       # Số tài khoản nhà trường
    account_name = 'TRUONG MAM NON' # Tên chủ tài khoản (viết hoa không dấu)
    amount = int(hd.tong_tien)
    add_info = hd.noi_dung_chuyen_khoan.replace(' ', '%20')

    qr_url = f"https://img.vietqr.io/image/{bank_id}-{account_no}-compact2.png?amount={amount}&addInfo={add_info}&accountName={account_name}"

    return render_template('thanh_toan.html', hd=hd, qr_url=qr_url)
@app.route('/hoc-phi/hoa-don/<int:hoa_don_id>')
@login_required
def xuat_hoa_don(hoa_don_id):
    hd = dao.get_hoa_don_by_id(hoa_don_id)
    if not hd:
        flash('Không tìm thấy hóa đơn!', 'danger')
        return redirect(url_for('quan_li_hoc_phi'))

    return render_template('hoa_don.html', hd=hd, TrangThaiHoaDonEnum=TrangThaiHoaDonEnum)

