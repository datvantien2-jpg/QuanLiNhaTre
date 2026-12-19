from QLNhaTr_base.models import User, Tre,QuyDinh, HocPhi, HoaDon, TrangThaiHoaDonEnum
from QLNhaTr_base import db
import hashlib
import cloudinary
import cloudinary.uploader
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

# Kiểm tra đăng nhập
def authenticate(username, password):
    password = str(hashlib.md5(password.strip().encode('utf-8')).hexdigest())

    return User.query.filter(User.username == username.strip(), User.password == password).first()

# Lấy người dùng theo ID
def get_user_by_id(user_id):
    return User.query.get(int(user_id))

def check_existing_username(username):
    return User.query.filter(User.username==username.strip()).first()

def add_user(full_name, username, password, avatar=None):
    password = str(hashlib.md5(password.strip().encode('utf-8')).hexdigest())

    u = User(full_name=full_name.strip(), username=username.strip(), password=password)
    if avatar:
        res = cloudinary.uploader.upload(avatar)
        u.avatar = res['secure_url']

    db.session.add(u)
    db.session.commit()

def get_all_tre(kw=None):
    query = Tre.query
    if kw:
        query = query.filter(Tre.ho_ten.ilike(f"%{kw.strip()}%"))
    return query.order_by(Tre.id.desc()).all()

def get_tre_by_id(tre_id):
    return Tre.query.get(int(tre_id))

def add_tre(ho_ten, ngay_sinh, gioi_tinh, dia_chi=""):
    ngay_sinh_date = datetime.strptime(ngay_sinh, "%Y-%m-%d").date()
    t = Tre(ho_ten=ho_ten.strip(),ngay_sinh=ngay_sinh_date,gioi_tinh=gioi_tinh,dia_chi=dia_chi.strip())
    db.session.add(t)
    db.session.commit()
    return t

def update_tre(tre_id, ho_ten, ngay_sinh, gioi_tinh, dia_chi=""):
    t = get_tre_by_id(tre_id)
    if t:
        t.ho_ten = ho_ten.strip()
        t.ngay_sinh = datetime.strptime(ngay_sinh, "%Y-%m-%d").date()
        t.gioi_tinh = gioi_tinh
        t.dia_chi = dia_chi.strip()
        db.session.commit()
    return t

def delete_tre(tre_id):
    t = get_tre_by_id(tre_id)
    if t:
        db.session.delete(t)
        db.session.commit()
        return True
    return False

#ql hoc phi
def get_quy_dinh_hien_tai():
    qd = QuyDinh.query.order_by(QuyDinh.id.desc()).first()
    if not qd:
        qd = QuyDinh(tien_an=500000, hoc_phi=1500000, si_so_toi_da=25)
        db.session.add(qd)
        db.session.commit()
    return qd
def get_ds_tre_dang_hoc():
    return Tre.query.all()
def get_hoc_phi_theo_nam_hoc(nam_hoc):
    return HocPhi.query.filter_by(nam=nam_hoc).order_by(HocPhi.id.desc()).all()


def tao_phieu_hoc_phi_cho_tre(tre_id, nam_hoc, co_an=False):
    qd = get_quy_dinh_hien_tai()

    # Không cho lập trùng phiếu cùng 1 trẻ trong cùng 1 năm học
    da_co = HocPhi.query.filter_by(tre_id=tre_id, nam=nam_hoc).first()
    if da_co:
        return None, 'Trẻ này đã có phiếu học phí trong năm học này.'

    tien_hoc_phi = float(qd.hoc_phi)
    tien_an = float(qd.tien_an) if co_an else 0.0
    tong_tien = tien_hoc_phi + tien_an

    hp = HocPhi(
        ten_hoc_phi=f"Học phí năm học {nam_hoc}",
        tre_id=tre_id,
        thang=0,
        nam=nam_hoc,
        tien_hoc_phi=tien_hoc_phi,
        tien_an=tien_an,
        so_tien=tong_tien
    )
    db.session.add(hp)
    db.session.flush()  # Để lấy được hp.id trước khi commit

    hd = HoaDon(
        hoc_phi_id=hp.id,
        tong_tien=tong_tien,
        trang_thai= TrangThaiHoaDonEnum.CHUA_DONG,
        noi_dung_chuyen_khoan=f"HOC PHI {nam_hoc} TRE {tre_id}"
    )
    db.session.add(hd)
    db.session.commit()
    return hp, 'Tạo phiếu học phí thành công.'


def bat_tat_tien_an(hoc_phi_id):
    hp = HocPhi.query.get(hoc_phi_id)
    if not hp:
        return False
    if hp.hoa_don and hp.hoa_don.trang_thai == TrangThaiHoaDonEnum.DA_DONG:
        return False
    qd = get_quy_dinh_hien_tai()
    if hp.tien_an and hp.tien_an > 0:
        hp.tien_an = 0.0
    else:
        hp.tien_an = float(qd.tien_an)

    hp.so_tien = float(hp.tien_hoc_phi) + float(hp.tien_an)
    if hp.hoa_don:
        hp.hoa_don.tong_tien = hp.so_tien

    db.session.commit()
    return True
def get_ds_hoc_phi(kw=None, thang=None, nam=None, trang_thai=None):
    query = HocPhi.query.join(Tre).outerjoin(HoaDon)

    if kw:
        query = query.filter(Tre.ho_ten.ilike(f"%{kw.strip()}%"))
    if thang:
        query = query.filter(HocPhi.thang == int(thang))
    if nam:
        query = query.filter(HocPhi.nam == int(nam))
    if trang_thai == 'da_dong':
        query = query.filter(HoaDon.trang_thai == TrangThaiHoaDonEnum.DA_DONG)
    elif trang_thai == 'chua_dong':
        query = query.filter(HoaDon.trang_thai == TrangThaiHoaDonEnum.CHUA_DONG)

    return query.order_by(HocPhi.id.desc()).all()



def get_hoa_don_by_id(hoa_don_id):
    return HoaDon.query.get(int(hoa_don_id))


def xac_nhan_dong_hoc_phi(hoa_don_id, nguoi_thu_id, phuong_thuc='Chuyển khoản'):
    hd = get_hoa_don_by_id(hoa_don_id)
    if hd:
        hd.trang_thai = TrangThaiHoaDonEnum.DA_DONG
        hd.ngay_lap_hd = datetime.now()
        hd.nguoi_thu_id = nguoi_thu_id
        hd.phuong_thuc = phuong_thuc
        db.session.commit()
        return hd
    return None