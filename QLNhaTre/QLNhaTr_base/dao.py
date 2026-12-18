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
def cap_nhat_quy_dinh(hoc_phi, tien_an):
    qd_cu = get_quy_dinh_hien_tai()
    qd_moi = QuyDinh(
        hoc_phi=float(hoc_phi),
        tien_an=float(tien_an),
        si_so_toi_da=qd_cu.si_so_toi_da
    )
    db.session.add(qd_moi)
    db.session.commit()
    return qd_moi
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

def tao_hoc_phi_thang(thang, nam):
    qd = get_quy_dinh_hien_tai()
    ds_tre = Tre.query.all()
    so_luong_tao = 0

    for t in ds_tre:
        ton_tai = HocPhi.query.filter_by(tre_id=t.id, thang=int(thang), nam=int(nam)).first()
        if not ton_tai:
            tong_tien = qd.hoc_phi + qd.tien_an
            hp = HocPhi(
                ten_hoc_phi=f"Học phí tháng {thang}/{nam}",
                thang=int(thang),
                nam=int(nam),
                tien_hoc_phi=qd.hoc_phi,
                tien_an=qd.tien_an,
                so_tien=tong_tien,
                tre_id=t.id
            )
            db.session.add(hp)
            db.session.flush()

            hd = HoaDon(
                tong_tien=tong_tien,
                trang_thai=TrangThaiHoaDonEnum.CHUA_DONG,
                noi_dung_chuyen_khoan=f"HP T{thang}{nam} {t.ho_ten}",
                hoc_phi_id=hp.id
            )
            db.session.add(hd)
            so_luong_tao += 1

    db.session.commit()
    return so_luong_tao

def get_hoa_don_by_id(hoa_don_id):
    return HoaDon.query.get(int(hoa_don_id))


def xac_nhan_dong_hoc_phi(hoa_don_id, nguoi_thu_id):
    hd = get_hoa_don_by_id(hoa_don_id)
    if hd:
        hd.trang_thai = TrangThaiHoaDonEnum.DA_DONG
        hd.ngay_lap_hd = datetime.now()
        hd.nguoi_thu_id = nguoi_thu_id
        db.session.commit()
        return hd
    return None