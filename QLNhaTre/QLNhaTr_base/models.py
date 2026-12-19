from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, Date, ForeignKey, Enum,DateTime, Float
from sqlalchemy.orm import relationship
from QLNhaTr_base import db
from enum import Enum as RoleEnum
from flask_login import UserMixin


class BaseModel(db.Model):
    __abstract__ = True

    id = Column(Integer, primary_key=True, autoincrement=True)


# Phân quyền người dùng
class UserRoleEnum(RoleEnum):
    ADMIN = 1
    GIAO_VIEN = 2


# Bảng tài khoản
class User(BaseModel, UserMixin):
    full_name = Column(String(100), nullable=False)
    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(255), nullable=False)
    avatar = Column(String(100),
                    default='https://res.cloudinary.com/istlvwek/image/upload/f_auto/q_auto/download_3.jpg')
    role = Column(Enum(UserRoleEnum), default=UserRoleEnum.GIAO_VIEN)

    def __str__(self):
        return self.full_name


# Bảng trẻ
class Tre(BaseModel):
    ho_ten = Column(String(100), nullable=False)
    ngay_sinh = Column(Date, nullable=False)
    gioi_tinh = Column(String(10), nullable=False)
    dia_chi = Column(String(255))

    phu_huynh = relationship('TrePhuHuynh',backref='tre',lazy=True,cascade='all, delete-orphan')

    def __str__(self):
        return self.ho_ten


# Bảng phụ huynh
class PhuHuynh(BaseModel):
    ho_ten = Column(String(100), nullable=False)
    so_dien_thoai = Column(String(15), nullable=False)
    email = Column(String(100))
    dia_chi = Column(String(255))

    tre = relationship('TrePhuHuynh',backref='phu_huynh',lazy=True)

    def __str__(self):
        return self.ho_ten


# Bảng trung gian trẻ - phụ huynh
class TrePhuHuynh(BaseModel):
    tre_id = Column(Integer, ForeignKey(Tre.id), nullable=False)
    phu_huynh_id = Column(Integer, ForeignKey(PhuHuynh.id), nullable=False)

    la_nguoi_dai_dien = Column(Boolean, default=False)


# Bảng lớp học
class LopHoc(BaseModel):
    ten_lop = Column(String(50), nullable=False, unique=True)
    si_so_toi_da = Column(Integer, default=25)

    def __str__(self):
        return self.ten_lop

# Trạng thái hóa đơn học phí
class TrangThaiHoaDonEnum(RoleEnum):
    CHUA_DONG = 1
    DA_DONG = 2


# Bảng quy định chung (lấy tiền ăn, học phí mặc định)
class QuyDinh(BaseModel):
    tien_an = Column(Float, nullable=False, default=500000)      # Tiền ăn / tháng
    hoc_phi = Column(Float, nullable=False, default=1500000)     # Học phí / tháng
    si_so_toi_da = Column(Integer, default=25)
    ngay_cap_nhat = Column(DateTime, default=datetime.now)


# Bảng học phí (ghi nhận khoản thu của từng trẻ theo tháng/năm)
class HocPhi(BaseModel):
    ten_hoc_phi = Column(String(150), nullable=False)  # VD: "Học phí tháng 12/2026"
    thang = Column(Integer, nullable=False)
    nam = Column(Integer, nullable=False)
    tien_hoc_phi = Column(Float, nullable=False, default=0)
    tien_an = Column(Float, nullable=False, default=0)
    so_tien = Column(Float, nullable=False)            # Tổng = tien_hoc_phi + tien_an

    tre_id = Column(Integer, ForeignKey(Tre.id), nullable=False)
    tre = relationship('Tre', backref='ds_hoc_phi', lazy=True)

    hoa_don = relationship('HoaDon', backref='hoc_phi', uselist=False, lazy=True, cascade='all, delete-orphan')

    def __str__(self):
        return self.ten_hoc_phi


# Bảng hóa đơn thanh toán học phí
class HoaDon(BaseModel):
    ngay_lap_hd = Column(DateTime, default=datetime.now)
    tong_tien = Column(Float, nullable=False)
    trang_thai = Column(Enum(TrangThaiHoaDonEnum), default=TrangThaiHoaDonEnum.CHUA_DONG)
    noi_dung_chuyen_khoan = Column(String(255))

    hoc_phi_id = Column(Integer, ForeignKey(HocPhi.id), nullable=False, unique=True)
    nguoi_thu_id = Column(Integer, ForeignKey(User.id), nullable=True)
    nguoi_thu = relationship('User', backref='ds_hoa_don_thu', lazy=True)
    phuong_thuc = db.Column(db.String(50), default='Chuyển khoản')