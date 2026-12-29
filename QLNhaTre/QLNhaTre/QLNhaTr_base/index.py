from datetime import datetime, date
import uuid
import re

from flask import render_template, request, redirect, flash, url_for, session
from flask_login import login_user, logout_user, login_required, current_user
from QLNhaTr_base import app, db, login, dao
from QLNhaTr_base.models import TrangThaiHoaDonEnum

FEATURES = [
    {
        "title": "Quản lí trẻ",
        "description": "Thêm, tra cứu, cập nhật và quản lí hồ sơ trẻ.",
        "slug": "quan-li-tre"
    },
    {
        "title": "Lập danh sách lớp",
        "description": "Sắp xếp trẻ vào lớp và theo dõi sĩ số.",
        "slug": "danh-sach-lop"
    },
    {
        "title": "Quản lí học phí",
        "description": "Theo dõi học phí, tiền ăn và các khoản thu.",
        "slug": "hoc-phi"
    },
    {
        "title": "Ghi nhận sức khỏe",
        "description": "Ghi nhận tình trạng sức khỏe hằng ngày của trẻ.",
        "slug": "suc-khoe"
    },
]


def _valid_phone(value):
    return bool(re.fullmatch(r"[0-9]{10}", value or ""))

@app.route("/")
def index():
    return render_template('index.html', features=FEATURES)



@app.route('/login')
def login_view():
    return render_template('login.html')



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

    return redirect('/login') 



@app.route('/register')
def register_view():
    return render_template('register.html')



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


@app.route('/logout', methods=['post'])
@login_required
def logout_view():
    logout_user()

    flash('Bạn đã đăng xuất!', 'success')

    return redirect(url_for('index'))



@app.route('/feature/<slug>')
@login_required
def feature(slug):
    selected = next(
        (item for item in FEATURES if item['slug'] == slug),
        None
    )
    if selected is None:
        return render_template('404.html'), 404

    
    if slug == 'quan-li-tre':
        return redirect(url_for('quan_li_tre'))

    if slug == 'suc-khoe':
        return redirect(url_for('kham_suc_khoe'))

    if slug == 'danh-sach-lop':
        return redirect(url_for('lap_danh_sach_lop'))

    
    if slug == 'hoc-phi':
        return redirect(url_for('quan_li_hoc_phi'))

    return render_template('feature.html', feature=selected)

@app.route('/quan-li-tre')
@login_required
def quan_li_tre():
    kw = request.args.get('kw', '').strip()
    ds_tre = dao.get_all_tre(kw=kw)
    rows = []
    for index, tre in enumerate(ds_tre, 1):
        link = next((x for x in tre.phu_huynh if x.la_nguoi_dai_dien), tre.phu_huynh[0] if tre.phu_huynh else None)
        rows.append({
            'stt': index, 'ho_ten': tre.ho_ten,
            'ngay_sinh': tre.ngay_sinh.strftime('%d/%m/%Y'),
            'gioi_tinh': tre.gioi_tinh, 'ph_ho_ten': link.phu_huynh.ho_ten if link else '',
            'ph_sdt': link.phu_huynh.so_dien_thoai if link else '',
            'edit_url': url_for('sua_tre', tre_id=tre.id),
            'action_url': url_for('xoa_tre', tre_id=tre.id), 'action_label': 'Xóa',
            'action_confirm': 'Bạn có chắc muốn xóa hồ sơ trẻ và các dữ liệu liên quan?'
        })
    return render_template('quan_li_tre.html', ds_tre=ds_tre, rows=rows, kw=kw)


@app.route('/quan-li-tre/sua/<int:tre_id>', methods=['GET', 'POST'])
@login_required
def sua_tre(tre_id):
    tre = dao.get_tre_by_id(tre_id)
    if tre is None:
        return render_template('404.html'), 404

    from_class = request.values.get('from_class') == '1'
    nien_khoa_id = request.values.get('nien_khoa_id', type=int)
    links = sorted(tre.phu_huynh, key=lambda link: not link.la_nguoi_dai_dien)
    parent_values = [link.phu_huynh for link in links]
    ph1 = parent_values[0] if parent_values else None
    ph2 = parent_values[1] if len(parent_values) > 1 else None

    if request.method == 'POST':
        child_data = {
            'ho_ten': request.form.get('ho_ten', '').strip(),
            'ngay_sinh': request.form.get('ngay_sinh', '').strip(),
            'gioi_tinh': request.form.get('gioi_tinh', '').strip(),
            'dia_chi': request.form.get('dia_chi', '').strip()
        }
        ph1_data = {
            'id': request.form.get('ph1_id', type=int),
            'ho_ten': request.form.get('ph1_ho_ten', '').strip(),
            'so_dien_thoai': request.form.get('ph1_sdt', '').strip(),
            'email': request.form.get('ph1_email', '').strip(),
            'la_nguoi_dai_dien': True
        }
        ph2_name = request.form.get('ph2_ho_ten', '').strip()
        ph2_phone = request.form.get('ph2_sdt', '').strip()
        ph2_email = request.form.get('ph2_email', '').strip()
        has_ph2 = bool(ph2_name or ph2_phone or ph2_email)
        errors = []
        if not all([child_data['ho_ten'], child_data['ngay_sinh'], child_data['gioi_tinh'], ph1_data['ho_ten'], ph1_data['so_dien_thoai']]):
            errors.append('Vui lòng nhập đủ các trường bắt buộc của trẻ và phụ huynh đại diện.')
        if ph1_data['so_dien_thoai'] and not _valid_phone(ph1_data['so_dien_thoai']):
            errors.append('Số điện thoại phụ huynh phải gồm đúng 10 chữ số.')
        if has_ph2 and (not ph2_name or not ph2_phone):
            errors.append('Nếu nhập phụ huynh thứ hai, cần nhập cả họ tên và số điện thoại.')
        if has_ph2 and not _valid_phone(ph2_phone):
            errors.append('Số điện thoại phụ huynh thứ hai phải gồm đúng 10 chữ số.')
        try:
            datetime.strptime(child_data['ngay_sinh'], '%Y-%m-%d')
        except ValueError:
            errors.append('Ngày sinh không hợp lệ.')

        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                if dao.find_duplicate_tre(child_data['ho_ten'], child_data['ngay_sinh'], child_data['gioi_tinh'], child_data['dia_chi'], exclude_id=tre_id):
                    raise ValueError('Đã tồn tại hồ sơ trẻ có cùng họ tên, ngày sinh, giới tính và địa chỉ.')
                parents_data = [ph1_data]
                if has_ph2:
                    parents_data.append({
                        'id': request.form.get('ph2_id', type=int),
                        'ho_ten': ph2_name, 'so_dien_thoai': ph2_phone,
                        'email': ph2_email, 'la_nguoi_dai_dien': False
                    })
                dao.update_tre_with_parents(tre_id, child_data, parents_data)
                if from_class:
                    draft = _get_draft()
                    for row in draft.get('ds_tre', []):
                        if row.get('existing_id') == tre_id:
                            row.update(child_data)
                            row.update({'ph_ho_ten': ph1_data['ho_ten'], 'ph_sdt': ph1_data['so_dien_thoai']})
                    _save_draft(draft)
                flash(f'Đã cập nhật đầy đủ hồ sơ của bé {child_data["ho_ten"]}.', 'success')
                if from_class and nien_khoa_id:
                    return redirect(url_for('lap_danh_sach_lop', nien_khoa_id=nien_khoa_id))
                return redirect(url_for('quan_li_tre'))
            except Exception as ex:
                db.session.rollback()
                flash(f'Cập nhật thất bại: {str(ex)}', 'error')

        
        ph1 = type('ParentForm', (), {'id': ph1_data['id'], 'ho_ten': ph1_data['ho_ten'], 'so_dien_thoai': ph1_data['so_dien_thoai'], 'email': ph1_data['email']})()
        ph2 = type('ParentForm', (), {'id': request.form.get('ph2_id', type=int), 'ho_ten': ph2_name, 'so_dien_thoai': ph2_phone, 'email': ph2_email})() if has_ph2 else None
        tre.ho_ten = child_data['ho_ten'] or tre.ho_ten
        try:
            tre.ngay_sinh = datetime.strptime(child_data['ngay_sinh'], '%Y-%m-%d').date()
        except ValueError:
            pass
        tre.gioi_tinh = child_data['gioi_tinh'] or tre.gioi_tinh
        tre.dia_chi = child_data['dia_chi']

    return render_template('sua_tre.html', tre=tre, ph1=ph1, ph2=ph2,
                           from_class=from_class, nien_khoa_id=nien_khoa_id)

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

@app.route('/quan-li-tre/them', methods=['POST'])
@login_required
def them_tre():
    ho_ten = request.form.get('ho_ten', '').strip()
    ngay_sinh = request.form.get('ngay_sinh', '').strip()
    gioi_tinh = request.form.get('gioi_tinh', '').strip()
    dia_chi = request.form.get('dia_chi', '').strip()

    
    ph1 = {
        'ho_ten': request.form.get('ph1_ho_ten', '').strip(),
        'so_dien_thoai': request.form.get('ph1_sdt', '').strip(),
        'email': request.form.get('ph1_email', '').strip(),
        'dia_chi': dia_chi,
        'la_nguoi_dai_dien': True
    }

    
    ph2_ten = request.form.get('ph2_ho_ten', '').strip()
    ph2_sdt = request.form.get('ph2_sdt', '').strip()
    has_ph2 = bool(ph2_ten or ph2_sdt)
    ph2 = {
        'ho_ten': ph2_ten,
        'so_dien_thoai': ph2_sdt,
        'email': request.form.get('ph2_email', '').strip(),
        'dia_chi': dia_chi,
        'la_nguoi_dai_dien': False
    } if has_ph2 else None

    
    if not ho_ten or not ngay_sinh or not gioi_tinh or not ph1['ho_ten'] or not ph1['so_dien_thoai']:
        flash('Vui lòng nhập đầy đủ: tên trẻ, ngày sinh, giới tính, tên và SĐT phụ huynh 1!', 'error')
        return redirect(url_for('quan_li_tre'))

    if has_ph2 and (not ph2_ten or not ph2_sdt):
        flash('Nếu nhập phụ huynh thứ 2, vui lòng nhập đủ cả tên và số điện thoại!', 'error')
        return redirect(url_for('quan_li_tre'))
    if not _valid_phone(ph1['so_dien_thoai']) or (ph2 and not _valid_phone(ph2['so_dien_thoai'])):
        flash('Số điện thoại phụ huynh phải gồm đúng 10 chữ số.', 'error')
        return redirect(url_for('quan_li_tre'))

    
    dup_tre = dao.find_duplicate_tre(ho_ten, ngay_sinh, gioi_tinh, dia_chi)
    dup_ph1 = dao.find_duplicate_phu_huynh(ph1['ho_ten'], ph1['so_dien_thoai'])
    dup_ph2 = dao.find_duplicate_phu_huynh(ph2['ho_ten'], ph2['so_dien_thoai']) if ph2 else []

    
    if dup_tre or dup_ph1 or dup_ph2:
        tre_data = {
            'ho_ten': ho_ten,
            'ngay_sinh': ngay_sinh,
            'gioi_tinh': gioi_tinh,
            'dia_chi': dia_chi
        }
        return render_template(
            'xac_nhan_them_tre.html',
            tre_data=tre_data,
            ph1=ph1,
            ph2=ph2,
            dup_tre=dup_tre,
            dup_ph1=dup_ph1,
            dup_ph2=dup_ph2
        )

    
    try:
        parents_to_save = [{'action': 'new', **ph1}]
        if ph2:
            parents_to_save.append({'action': 'new', **ph2})

        dao.save_tre_with_parents(
            tre_data={'action': 'new', 'ho_ten': ho_ten, 'ngay_sinh': ngay_sinh,
                      'gioi_tinh': gioi_tinh, 'dia_chi': dia_chi},
            parents_data=parents_to_save
        )
        flash(f'Đã thêm bé {ho_ten} thành công!', 'success')
    except Exception as ex:
        db.session.rollback()
        flash(f'Thêm trẻ thất bại: {str(ex)}', 'error')

    return redirect(url_for('quan_li_tre'))

@app.route('/quan-li-tre/xac-nhan-them', methods=['POST'])
@login_required
def xac_nhan_them_tre():
    try:
        if request.form.get('ph1_confirm') == 'no' or request.form.get('ph2_confirm') == 'no':
            flash('Bạn đã chọn không sử dụng thông tin phụ huynh trùng. Vui lòng nhập thông tin phụ huynh khác.', 'error')
            return redirect(url_for('quan_li_tre'))

        tre_choice = request.form.get('tre_choice', 'new')
        tre_data = {
            'action': 'existing' if tre_choice.startswith('existing:') else 'new',
            'existing_id': tre_choice.split(':', 1)[1] if tre_choice.startswith('existing:') else None,
            'ho_ten': request.form.get('ho_ten', '').strip(),
            'ngay_sinh': request.form.get('ngay_sinh', '').strip(),
            'gioi_tinh': request.form.get('gioi_tinh', '').strip(),
            'dia_chi': request.form.get('dia_chi', '').strip()
        }
        parents_data = []
        for prefix, representative in [('ph1', True), ('ph2', False)]:
            name = request.form.get(f'{prefix}_ho_ten', '').strip()
            phone = request.form.get(f'{prefix}_sdt', '').strip()
            if prefix == 'ph2' and not (name or phone):
                continue
            if not name or not _valid_phone(phone):
                raise ValueError('Thông tin phụ huynh không hợp lệ. Số điện thoại phải gồm đúng 10 chữ số.')
            matches = dao.find_duplicate_phu_huynh(name, phone)
            choice = 'new'
            if matches:
                if request.form.get(f'{prefix}_confirm') != 'yes':
                    raise ValueError('Thông tin phụ huynh đã tồn tại. Vui lòng xác nhận sử dụng hoặc quay lại nhập thông tin khác.')
                existing_id = request.form.get(f'{prefix}_existing_id', type=int)
                if existing_id not in {parent.id for parent in matches}:
                    raise ValueError('Hồ sơ phụ huynh xác nhận không hợp lệ.')
                choice = f'existing:{existing_id}'
            elif request.form.get(f'{prefix}_confirm') == 'yes':
                raise ValueError('Thông tin phụ huynh đã thay đổi. Vui lòng kiểm tra và thử lại.')
            parents_data.append({
                'action': 'existing' if choice.startswith('existing:') else 'new',
                'existing_id': choice.split(':', 1)[1] if choice.startswith('existing:') else None,
                'ho_ten': name, 'so_dien_thoai': phone,
                'email': request.form.get(f'{prefix}_email', '').strip(),
                'dia_chi': tre_data['dia_chi'],
                'la_nguoi_dai_dien': representative
            })

        dao.save_tre_with_parents(tre_data=tre_data, parents_data=parents_data)
        flash('Đã lưu hồ sơ trẻ và phụ huynh theo lựa chọn của bạn!', 'success')
    except Exception as ex:
        db.session.rollback()
        flash(f'Lưu thất bại: {str(ex)}', 'error')
    return redirect(url_for('quan_li_tre'))


@login.user_loader
def load_user(user_id):
    return dao.get_user_by_id(user_id)


def _get_draft():
    return session.get('lap_lop_draft', {
        'editing_lop_id': None,
        'ten_lop': '',
        'nien_khoa_id': None,
        'ten_nien_khoa': '',
        'ds_tre': []
    })

def _save_draft(draft):
    session['lap_lop_draft'] = draft
    session.modified = True


@app.route('/lap-danh-sach-lop', methods=['GET'])
@login_required
def lap_danh_sach_lop():
    draft = _get_draft()
    qd = dao.get_quy_dinh()
    ds_nien_khoa = dao.get_all_nien_khoa()

    
    nien_khoa_id = request.args.get('nien_khoa_id', type=int) or draft.get('nien_khoa_id')
    if not nien_khoa_id and ds_nien_khoa:
        nien_khoa_id = ds_nien_khoa[0].id

    selected_nk = dao.get_nien_khoa_by_id(nien_khoa_id) if nien_khoa_id else None
    ds_lop = dao.get_lops_by_nien_khoa(selected_nk.id) if selected_nk else []

    dup_tre = session.get('lap_lop_dup_tre')
    pending_tre = session.get('lap_lop_pending_tre')
    draft_rows = []
    for index, item in enumerate(draft['ds_tre'], 1):
        edit_url = (url_for('sua_tre', tre_id=item['existing_id'], from_class=1, nien_khoa_id=draft.get('nien_khoa_id'))
                    if item.get('existing_id') else url_for('sua_tre_tam', uid=item['uid']))
        draft_rows.append({
            'stt': index, 'ho_ten': item['ho_ten'],
            'ngay_sinh': datetime.strptime(item['ngay_sinh'], '%Y-%m-%d').strftime('%d/%m/%Y'),
            'gioi_tinh': item['gioi_tinh'],
            'ph_ho_ten': item.get('ph_ho_ten') or item.get('ph1_ho_ten'),
            'ph_sdt': item.get('ph_sdt') or item.get('ph1_sdt'),
            'edit_url': edit_url,
            'action_url': url_for('lop_xoa_tre_tam', uid=item['uid']),
            'action_label': 'Xóa', 'action_confirm': 'Xóa trẻ khỏi danh sách lớp tạm?'
        })

    return render_template(
        'lap_danh_sach_lop.html', draft=draft, qd=qd,
        ds_nien_khoa=ds_nien_khoa, selected_nk=selected_nk,
        ds_lop=ds_lop, draft_rows=draft_rows,
        dup_tre=dup_tre, pending_tre=pending_tre
    )


@app.route('/lap-danh-sach-lop/tao-lop', methods=['POST'])
@login_required
def tao_ten_lop():
    ten_lop = request.form.get('ten_lop', '').strip()
    nien_khoa_id = request.form.get('nien_khoa_id', type=int)
    nk = dao.get_nien_khoa_by_id(nien_khoa_id) if nien_khoa_id else None

    if not ten_lop:
        flash('Vui lòng nhập tên lớp!', 'error')
    elif not nk:
        flash('Vui lòng chọn niên khóa hợp lệ (hãy thêm dữ liệu vào bảng nien_khoa trước)!', 'error')
    elif dao.check_existing_lop(ten_lop, nk.id):
        flash(f'Tên lớp "{ten_lop}" đã được khai báo trong niên khóa này!', 'error')
    else:
        draft = _get_draft()
        draft['ten_lop'] = ten_lop
        draft['nien_khoa_id'] = nk.id
        draft['ten_nien_khoa'] = nk.ten_nien_khoa
        _save_draft(draft)
        flash(f'Đã khởi tạo lớp "{ten_lop}" ({nk.ten_nien_khoa}). Mời bạn thêm trẻ vào danh sách.', 'success')

    return redirect(url_for('lap_danh_sach_lop'))



@app.route('/lap-danh-sach-lop/huy', methods=['POST'])
@login_required
def huy_lap_lop():
    session.pop('lap_lop_draft', None)
    session.pop('lap_lop_dup_tre', None)
    session.pop('lap_lop_pending_tre', None)
    return redirect(url_for('lap_danh_sach_lop'))



@app.route('/lap-danh-sach-lop/them-tre', methods=['POST'])
@login_required
def lop_them_tre_tam():
    draft = _get_draft()
    qd = dao.get_quy_dinh()
    if not draft['ten_lop']:
        flash('Vui lòng nhập tên lớp trước khi thêm trẻ!', 'error')
        return redirect(url_for('lap_danh_sach_lop'))
    if len(draft['ds_tre']) >= qd.si_so_toi_da:
        flash(f'Lớp đã đầy (tối đa {qd.si_so_toi_da} trẻ). Không thể thêm trẻ!', 'error')
        return redirect(url_for('lap_danh_sach_lop'))

    ho_ten = request.form.get('ho_ten', '').strip()
    ngay_sinh = request.form.get('ngay_sinh', '').strip()
    gioi_tinh = request.form.get('gioi_tinh', '').strip()
    ph_ho_ten = request.form.get('ph_ho_ten', '').strip()
    ph_sdt = request.form.get('ph_sdt', '').strip()
    if not all([ho_ten, ngay_sinh, gioi_tinh, ph_ho_ten, ph_sdt]):
        flash('Vui lòng nhập đủ tên trẻ, ngày sinh, giới tính, tên và số điện thoại phụ huynh.', 'error')
        return redirect(url_for('lap_danh_sach_lop'))
    if not _valid_phone(ph_sdt):
        flash('Số điện thoại phụ huynh phải gồm đúng 10 chữ số.', 'error')
        return redirect(url_for('lap_danh_sach_lop'))
    try:
        datetime.strptime(ngay_sinh, '%Y-%m-%d')
    except ValueError:
        flash('Ngày sinh không hợp lệ.', 'error')
        return redirect(url_for('lap_danh_sach_lop'))

    
    candidates = dao.find_possible_duplicate_tre(ho_ten, ngay_sinh, gioi_tinh)
    already_selected = {item.get('existing_id') for item in draft['ds_tre'] if item.get('existing_id')}
    candidates = [tre for tre in candidates if tre.id not in already_selected]
    pending_tre = {
        'ho_ten': ho_ten, 'ngay_sinh': ngay_sinh, 'gioi_tinh': gioi_tinh,
        'dia_chi': '', 'ngay_sinh_vn': datetime.strptime(ngay_sinh, '%Y-%m-%d').strftime('%d/%m/%Y'), 'ph_ho_ten': ph_ho_ten, 'ph_sdt': ph_sdt,
        'ph1_email': request.form.get('ph_email', '').strip(),
    }
    if candidates:
        session['lap_lop_pending_tre'] = pending_tre
        session['lap_lop_dup_tre'] = [
            {'id': t.id, 'ho_ten': t.ho_ten,
             'ngay_sinh_vn': t.ngay_sinh.strftime('%d/%m/%Y'),
             'gioi_tinh': t.gioi_tinh, 'dia_chi': t.dia_chi or ''} for t in candidates
        ]
        return redirect(url_for('lap_danh_sach_lop'))

    draft['ds_tre'].append({
        'uid': str(uuid.uuid4()), 'action': 'new', 'existing_id': None,
        **pending_tre
    })
    _save_draft(draft)
    flash(f'Đã thêm bé "{ho_ten}" vào danh sách.', 'success')
    return redirect(url_for('lap_danh_sach_lop'))

@app.route('/lap-danh-sach-lop/chon-tre-trung', methods=['POST'])
@login_required
def chon_tre_trung_cho_lop():
    draft = _get_draft()
    qd = dao.get_quy_dinh()
    if len(draft['ds_tre']) >= qd.si_so_toi_da:
        flash(f'Lớp đã đầy (tối đa {qd.si_so_toi_da} trẻ).', 'error')
        return redirect(url_for('lap_danh_sach_lop'))

    choice = request.form.get('tre_choice', 'new')
    pending = session.get('lap_lop_pending_tre') or {}
    if choice.startswith('existing:'):
        tre_id = int(choice.split(':', 1)[1])
        if any(item.get('existing_id') == tre_id for item in draft['ds_tre']):
            flash('Hồ sơ trẻ này đã có trong danh sách!', 'error')
            return redirect(url_for('lap_danh_sach_lop'))
        existed = dao.is_tre_in_any_lop(tre_id, draft['nien_khoa_id'])
        if existed and existed.lop_id != draft.get('editing_lop_id'):
            flash('Trẻ trong hồ sơ này đã thuộc một lớp khác trong niên khóa!', 'error')
            return redirect(url_for('lap_danh_sach_lop'))
        tre = dao.get_tre_by_id(tre_id)
        if not tre:
            flash('Không tìm thấy hồ sơ trẻ được chọn.', 'error')
            return redirect(url_for('lap_danh_sach_lop'))
        link = next((l for l in tre.phu_huynh if l.la_nguoi_dai_dien), tre.phu_huynh[0] if tre.phu_huynh else None)
        draft['ds_tre'].append({
            'uid': str(uuid.uuid4()), 'action': 'existing', 'existing_id': tre.id,
            'ho_ten': tre.ho_ten, 'ngay_sinh': tre.ngay_sinh.strftime('%Y-%m-%d'),
            'gioi_tinh': tre.gioi_tinh, 'dia_chi': tre.dia_chi or '',
            'ph_ho_ten': link.phu_huynh.ho_ten if link else '',
            'ph_sdt': link.phu_huynh.so_dien_thoai if link else ''
        })
        _save_draft(draft)
        session.pop('lap_lop_pending_tre', None)
        session.pop('lap_lop_dup_tre', None)
        flash(f'Đã thêm bé "{tre.ho_ten}" vào danh sách.', 'success')
    else:
        draft['ds_tre'].append({
            'uid': str(uuid.uuid4()), 'action': 'new', 'existing_id': None, **pending
        })
        _save_draft(draft)
        session.pop('lap_lop_pending_tre', None)
        session.pop('lap_lop_dup_tre', None)
        flash(f'Đã thêm hồ sơ mới của bé "{pending.get("ho_ten", "")}" vào danh sách.', 'success')
    return redirect(url_for('lap_danh_sach_lop'))


@app.route('/lap-danh-sach-lop/sua-tre-tam/<uid>', methods=['GET', 'POST'])
@login_required
def sua_tre_tam(uid):
    draft = _get_draft()
    item = next((row for row in draft['ds_tre'] if row['uid'] == uid), None)
    if not item or item.get('existing_id'):
        flash('Không tìm thấy hồ sơ tạm cần sửa.', 'error')
        return redirect(url_for('lap_danh_sach_lop'))

    display_item = dict(item)
    if request.method == 'POST':
        data = {
            'ho_ten': request.form.get('ho_ten', '').strip(),
            'ngay_sinh': request.form.get('ngay_sinh', '').strip(),
            'gioi_tinh': request.form.get('gioi_tinh', '').strip(),
            'dia_chi': request.form.get('dia_chi', '').strip(),
            'ph1_ho_ten': request.form.get('ph1_ho_ten', '').strip(),
            'ph1_sdt': request.form.get('ph1_sdt', '').strip(),
        }
        error = None
        if not all(data[k] for k in ('ho_ten', 'ngay_sinh', 'gioi_tinh', 'ph1_ho_ten', 'ph1_sdt')):
            error = 'Vui lòng nhập đủ các trường bắt buộc.'

        else:
            try:
                datetime.strptime(data['ngay_sinh'], '%Y-%m-%d')
            except ValueError:
                error = 'Ngày sinh không hợp lệ.'

        if error:
            flash(error, 'error')
            display_item.update(data)
        else:
            item.update(data)
            _save_draft(draft)
            flash('Đã cập nhật thông tin trẻ trong danh sách tạm.', 'success')
            return redirect(url_for('lap_danh_sach_lop'))

    ph1 = type('ParentForm', (), {
        'id': None,
        'ho_ten': display_item.get('ph1_ho_ten') or display_item.get('ph_ho_ten', ''),
        'so_dien_thoai': display_item.get('ph1_sdt') or display_item.get('ph_sdt', ''),
        'email': display_item.get('ph1_email', '')
    })()
    ph2 = type('ParentForm', (), {
        'id': None, 'ho_ten': display_item.get('ph2_ho_ten', ''),
        'so_dien_thoai': display_item.get('ph2_sdt', ''),
        'email': display_item.get('ph2_email', '')
    })() if display_item.get('ph2_ho_ten') or display_item.get('ph2_sdt') or display_item.get('ph2_email') else None
    return render_template('sua_tre.html', tre=display_item, ph1=ph1, ph2=ph2,
                           is_draft=True, draft_uid=uid, from_class=True,
                           nien_khoa_id=draft.get('nien_khoa_id'))


@app.route('/lap-danh-sach-lop/xoa-tam/<uid>', methods=['POST'])
@login_required
def lop_xoa_tre_tam(uid):
    draft = _get_draft()
    draft['ds_tre'] = [item for item in draft['ds_tre'] if item['uid'] != uid]
    _save_draft(draft)
    flash('Đã xóa trẻ khỏi danh sách.', 'success')
    return redirect(url_for('lap_danh_sach_lop'))



@app.route('/lap-danh-sach-lop/luu', methods=['POST'])
@login_required
def luu_danh_sach_lop():
    draft = _get_draft()
    qd = dao.get_quy_dinh()
    si_so = len(draft['ds_tre'])

    if not draft['ten_lop']:
        flash('Chưa có tên lớp!', 'error')
        return redirect(url_for('lap_danh_sach_lop'))

    if not draft.get('nien_khoa_id'):
        flash('Chưa chọn niên khóa!', 'error')
        return redirect(url_for('lap_danh_sach_lop'))

    if si_so < qd.si_so_toi_thieu or si_so > qd.si_so_toi_da:
        flash(
            f'Sĩ số hiện tại là {si_so} (quy định từ {qd.si_so_toi_thieu} đến {qd.si_so_toi_da} trẻ). '
            f'Vui lòng điều chỉnh trước khi lưu!',
            'error'
        )
        return redirect(url_for('lap_danh_sach_lop'))

    try:
        dao.save_or_update_lop(
            ten_lop=draft['ten_lop'],
            nien_khoa_id=draft['nien_khoa_id'],
            draft_list=draft['ds_tre'],
            editing_lop_id=draft.get('editing_lop_id')
        )
        ten_lop = draft['ten_lop']
        is_edit = bool(draft.get('editing_lop_id'))
        session.pop('lap_lop_draft', None)
        if is_edit:
            flash(f'Đã cập nhật danh sách lớp "{ten_lop}" thành công ({si_so} trẻ)!', 'success')
        else:
            flash(f'Đã lập danh sách lớp "{ten_lop}" thành công với {si_so} trẻ!', 'success')
    except Exception as ex:
        db.session.rollback()
        flash(f'Lưu danh sách lớp thất bại: {str(ex)}', 'error')

    return redirect(url_for('lap_danh_sach_lop'))

@app.route('/lap-danh-sach-lop/sua/<int:lop_id>', methods=['GET'])
@login_required
def chon_sua_lop(lop_id):
    nien_khoa_id = request.args.get('nien_khoa_id', type=int)
    draft = dao.get_lop_draft_by_id(lop_id, nien_khoa_id) if nien_khoa_id else None
    if not draft:
        flash('Không tìm thấy lớp học hoặc niên khóa!', 'error')
        return redirect(url_for('lap_danh_sach_lop'))

    _save_draft(draft)
    flash(f'Đang chỉnh sửa danh sách lớp "{draft["ten_lop"]}".', 'info')
    return redirect(url_for('lap_danh_sach_lop'))



@app.route('/quan-li-hoc-phi')
@login_required
def quan_li_hoc_phi():
    ds_nien_khoa = dao.get_all_nien_khoa()
    nk_id = request.args.get('nien_khoa_id', type=int)
    if not nk_id and ds_nien_khoa:
        nk_id = ds_nien_khoa[0].id
    selected_nk = dao.get_nien_khoa_by_id(nk_id) if nk_id else None
    ds_lop = dao.get_lops_by_nien_khoa(nk_id) if nk_id else []
    lop_id = request.args.get('lop_id', type=int)
    nam_hoc = dao.get_nien_khoa_start_year(selected_nk) if selected_nk else datetime.now().year
    quy_dinh = dao.get_quy_dinh_hien_tai()
    ds_hoc_phi = dao.get_hoc_phi_theo_nam_hoc(nam_hoc, lop_id, nk_id) if lop_id and nk_id else []
    ds_tre_lop = dao.get_tre_theo_lop(lop_id, nk_id) if lop_id and nk_id else []
    fee_map = {hp.tre_id: hp for hp in ds_hoc_phi}
    return render_template(
        'hoc_phi.html', ds_nien_khoa=ds_nien_khoa, selected_nk=selected_nk,
        ds_lop=ds_lop, lop_id=lop_id, nam_hoc=nam_hoc,
        ds_tre_lop=ds_tre_lop, fee_map=fee_map,
        quy_dinh=quy_dinh, ds_hoc_phi=ds_hoc_phi,
        TrangThaiHoaDonEnum=TrangThaiHoaDonEnum
    )


@app.route('/quan-li-hoc-phi/tao', methods=['POST'])
@login_required
def tao_hoc_phi_view():
    lop_id = request.form.get('lop_id', type=int)
    nk_id = request.form.get('nien_khoa_id', type=int)
    co_an = request.form.get('co_an') == 'on'
    if not lop_id or not nk_id:
        flash('Vui lòng chọn lớp và niên khóa.', 'error')
        return redirect(url_for('quan_li_hoc_phi'))
    try:
        created, skipped, msg = dao.tao_phieu_hoc_phi_cho_lop(lop_id, nk_id, co_an=co_an)
        flash(msg, 'success' if created or skipped else 'error')
    except Exception as ex:
        db.session.rollback()
        flash(f'Lập phiếu học phí thất bại: {ex}', 'error')
    return redirect(url_for('quan_li_hoc_phi', lop_id=lop_id, nien_khoa_id=nk_id))


@app.route('/quan-li-hoc-phi/doi-tien-an/<int:hoc_phi_id>', methods=['POST'])
@login_required
def doi_tien_an_view(hoc_phi_id):
    nam_hoc = request.form.get('nam_hoc', default=datetime.now().year, type=int)
    lop_id = request.form.get('lop_id', type=int)
    nk_id = request.form.get('nien_khoa_id', type=int)
    if dao.bat_tat_tien_an(hoc_phi_id):
        flash('Đã cập nhật trạng thái đăng ký tiền ăn.', 'success')
    else:
        flash('Không thể thay đổi tiền ăn (phiếu không tồn tại hoặc đã đóng).', 'error')
    return redirect(url_for('quan_li_hoc_phi', nam_hoc=nam_hoc, lop_id=lop_id, nien_khoa_id=nk_id))


@app.route('/hoc-phi/thanh-toan/<int:hoa_don_id>', methods=['GET', 'POST'])
@login_required
def thanh_toan_hoc_phi(hoa_don_id):
    hd = dao.get_hoa_don_by_id(hoa_don_id)
    if not hd:
        flash('Không tìm thấy hóa đơn!', 'danger')
        return redirect(url_for('quan_li_hoc_phi'))

    if request.method == 'POST':
        phuong_thuc = request.form.get('phuong_thuc', 'Chuyển khoản')
        dao.xac_nhan_dong_hoc_phi(hd.id, current_user.id, phuong_thuc=phuong_thuc)
        flash('Xác nhận đóng học phí thành công!', 'success')
        return redirect(url_for('xuat_hoa_don', hoa_don_id=hd.id))

    bank_id = 'MB'
    account_no = '0898783932'
    account_name = 'NGUYEN THI TRUC LAM'.replace(' ', '%20')
    amount = int(hd.tong_tien)
    noi_dung = (
        hd.noi_dung_chuyen_khoan or f"HOC PHI {hd.hoc_phi.tre.ho_ten} {hd.hoc_phi.nam}"
    )
    add_info = noi_dung.replace(' ', '%20')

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

@app.route('/kham-suc-khoe', methods=['GET', 'POST'])
@login_required
def kham_suc_khoe():
    from QLNhaTr_base.models import NamHoccuaTre
    ds_nk = dao.get_all_nien_khoa()
    lop_id = request.values.get('lop_id', type=int)
    nk_id = request.values.get('nk_id', type=int)
    ds_lop = dao.get_lops_by_nien_khoa(nk_id) if nk_id else []
    lop = next((l for l in ds_lop if l['id'] == lop_id), None)
    records = (NamHoccuaTre.query.filter_by(lop_id=lop_id, nien_khoa_id=nk_id, ngay_ket_thuc=None)
               .order_by(NamHoccuaTre.tre_id).all()) if lop else []
    children = [r.tre for r in records]

    form_data = request.form.to_dict()

    if request.method == 'GET' and request.args.get('sua') == '1':
        preview = session.get('fever_preview')

        if preview and preview.get('lop_id') == lop_id and preview.get('nk_id') == nk_id:
            form_data = preview.get('form_data', {})

    if request.method == 'POST':
        try:
            if not children:
                raise ValueError('Lớp không có trẻ hoặc lựa chọn không hợp lệ.')
            ngay = date.fromisoformat(request.form['ngay_kham'])
            ket_qua, fever = [], []
            for tre in children:
                raw_w = request.form.get(f'weight_{tre.id}', '').strip()
                raw_t = request.form.get(f'temp_{tre.id}', '').strip()
                w = float(raw_w) if raw_w else None
                t = float(raw_t) if raw_t else None
                if w is not None and not (0 < w < 300):
                    raise ValueError(f'Cân nặng của {tre.ho_ten} không hợp lệ.')
                if t is not None and not (25 <= t <= 45):
                    raise ValueError(f'Nhiệt độ của {tre.ho_ten} không hợp lệ.')
                note = request.form.get(f'note_{tre.id}', '').strip()

                da_xu_ly = (
                        t is not None and t > 37.5 and
                        request.form.get(f'trang_thai_{tre.id}') == 'DA_XU_LY'
                )

                link = None
                if t is not None and t > 37.5:
                    link = next(
                        (x for x in tre.phu_huynh if x.la_nguoi_dai_dien),
                        None
                    )

                ket_qua.append(dict(
                    tre_id=tre.id,
                    can_nang=w,
                    nhiet_do=t,
                    ghi_chu=note,
                    trang_thai_xu_ly=da_xu_ly,
                    ho_ten=tre.ho_ten,
                    parent_name=link.phu_huynh.ho_ten if t is not None and t > 37.5 and link else None,
                    parent_phone=link.phu_huynh.so_dien_thoai if t is not None and t > 37.5 and link else None
                ))
                if t is not None and t > 37.5:
                    fever.append(dict(
                        name=tre.ho_ten,
                        temp=t,
                        parent_name=link.phu_huynh.ho_ten if link else None,
                        phone=link.phu_huynh.so_dien_thoai if link else None,
                        da_xu_ly=da_xu_ly
                    ))
            session['fever_preview'] = dict(lop_id=lop_id, nk_id=nk_id, ngay=str(ngay), ket_qua=ket_qua, fever=fever,form_data=request.form.to_dict())
            return redirect(url_for('xac_nhan_suc_khoe'))
        except (ValueError, KeyError) as ex:
            flash(str(ex), 'error')

    return render_template(
        'kham_suc_khoe.html',
        ds_nk=ds_nk,
        ds_lop=ds_lop,
        nk_id=nk_id,
        lop_id=lop_id,
        children=children,
        today=date.today(),
        form_data=form_data
    )

@app.route('/kham-suc-khoe/xac-nhan', methods=['GET', 'POST'])
@login_required
def xac_nhan_suc_khoe():
    data = session.get('fever_preview')

    if not data:
        return redirect(url_for('kham_suc_khoe'))

    if request.method == 'POST':
        try:
            phieu_id = dao.luu_phieu_suc_khoe(
                data['lop_id'],
                data['nk_id'],
                date.fromisoformat(data['ngay']),
                current_user.id,
                data['ket_qua']
            )
        except Exception:
            db.session.rollback()
            app.logger.exception('Không thể lưu phiếu khám sức khỏe')
            flash('Không thể lưu phiếu khám sức khỏe. Vui lòng kiểm tra dữ liệu và thử lại.', 'error')
            return redirect(url_for(
                'kham_suc_khoe',
                nk_id=data['nk_id'],
                lop_id=data['lop_id'],
                sua=1
            ))

        co_tre_chua_ho_tro = any(
            item.get('nhiet_do') is not None and item['nhiet_do'] > 37.5 and not item.get('trang_thai_xu_ly', False)
            for item in data['ket_qua']
        )
        session.pop('fever_preview', None)
        if co_tre_chua_ho_tro:
            flash(
                'Đã lưu phiếu sức khỏe. Có trẻ bị sốt chưa được hỗ trợ.',
                'error'
            )
        else:
            flash('Đã lưu phiếu sức khỏe thành công.', 'success')

        return redirect(
            url_for('chi_tiet_suc_khoe', phieu_id=phieu_id)
        )

    return render_template(
        'xac_nhan_suc_khoe.html',
        data=data
    )

@app.route('/suc-khoe/lich-su')
@login_required
def lich_su_suc_khoe():
    nk_id = request.args.get('nk_id', type=int)
    lop_id = request.args.get('lop_id', type=int)

    ds_nk = dao.get_all_nien_khoa()

    if nk_id:
        ds_lop = dao.get_lops_by_nien_khoa(nk_id)
    else:
        ds_lop = dao.get_all_lop()

    ds = dao.get_ds_phieu_suc_khoe(nk_id, lop_id)

    return render_template(
        'lich_su_suc_khoe.html',
        ds=ds,
        ds_nk=ds_nk,
        ds_lop=ds_lop,
        nk_id=nk_id,
        lop_id=lop_id
    )

@app.route('/suc-khoe/<int:phieu_id>')
@login_required
def chi_tiet_suc_khoe(phieu_id):
    phieu = dao.get_phieu_suc_khoe(phieu_id)
    if not phieu:
        return render_template('404.html'), 404
    return render_template('chi_tiet_suc_khoe.html', phieu=phieu)
