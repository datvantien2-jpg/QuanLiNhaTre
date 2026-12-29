from sqlalchemy import Column, Integer, String, Boolean, Date, ForeignKey, Enum, Float, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from QLNhaTr_base import db, app
from enum import Enum as RoleEnum
from flask_login import UserMixin
from datetime import datetime


class BaseModel(db.Model):
    __abstract__ = True

    id = Column(Integer, primary_key=True, autoincrement=True)



class UserRoleEnum(RoleEnum):
    ADMIN = 1
    GIAO_VIEN = 2



class User(BaseModel, UserMixin):
    full_name = Column(String(100), nullable=False)
    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(255), nullable=False)
    avatar = Column(String(100),
                    default='https://res.cloudinary.com/istlvwek/image/upload/f_auto/q_auto/download_3.jpg')
    role = Column(Enum(UserRoleEnum), default=UserRoleEnum.GIAO_VIEN)

    def __str__(self):
        return self.full_name



class Tre(BaseModel):
    ho_ten = Column(String(100), nullable=False)
    ngay_sinh = Column(Date, nullable=False)
    gioi_tinh = Column(String(10), nullable=False)
    dia_chi = Column(String(255))

    phu_huynh = relationship('TrePhuHuynh',backref='tre',lazy=True,cascade='all, delete-orphan')

    def __str__(self):
        return self.ho_ten



class PhuHuynh(BaseModel):
    ho_ten = Column(String(100), nullable=False)
    so_dien_thoai = Column(String(15), nullable=False)
    email = Column(String(100))
    dia_chi = Column(String(255))

    tre = relationship('TrePhuHuynh',backref='phu_huynh',lazy=True)

    def __str__(self):
        return self.ho_ten



class TrePhuHuynh(BaseModel):
    tre_id = Column(Integer, ForeignKey(Tre.id), nullable=False)
    phu_huynh_id = Column(Integer, ForeignKey(PhuHuynh.id), nullable=False)

    la_nguoi_dai_dien = Column(Boolean, default=False)



class LopHoc(BaseModel):
    ten_lop = Column(String(50), nullable=False, unique=True)
    si_so_toi_da = Column(Integer, default=25)
    nam_hoc_cua_tre = relationship('NamHoccuaTre', backref='lop', lazy=True)
    nien_khoa_lop = relationship('LopNienKhoa', backref='lop', lazy=True, cascade='all, delete-orphan')

    def __str__(self):
        return self.ten_lop


class LopNienKhoa(BaseModel):
    
    __tablename__ = 'lop_nien_khoa'
    __table_args__ = (UniqueConstraint('lop_id', 'nien_khoa_id', name='uq_lop_nien_khoa'),)

    lop_id = Column(Integer, ForeignKey('lop_hoc.id'), nullable=False)
    nien_khoa_id = Column(Integer, ForeignKey('nien_khoa.id'), nullable=False)
    nien_khoa = relationship('NienKhoa', backref='lop_nien_khoa', lazy=True)

class NamHoccuaTre(BaseModel):
    __tablename__ = 'nam_hoc_cua_tre'

    nien_khoa_id = Column(Integer, ForeignKey('nien_khoa.id'), nullable=False)
    lop_id = Column(Integer, ForeignKey('lop_hoc.id'), nullable=False)
    tre_id = Column(Integer, ForeignKey('tre.id'), nullable=False)
    ngay_ghi_nhan = Column(DateTime, nullable=False, default=datetime.now)
    ngay_ket_thuc = Column(DateTime, nullable=True)

    tre = relationship('Tre', backref='nam_hoc', lazy=True)

class QuyDinh(BaseModel):
    __tablename__ = 'quy_dinh'

    tien_an = Column(Float, default=35000)
    hoc_phi = Column(Float, default=1500000)
    si_so_toi_thieu = Column(Integer, default=10)
    si_so_toi_da = Column(Integer, default=25)


class NienKhoa(BaseModel):
    __tablename__ = 'nien_khoa'

    ten_nien_khoa = Column(String(20), nullable=False, unique=True)  
    nam_bat_dau = Column(Integer, nullable=True)                     
    nam_ket_thuc = Column(Integer, nullable=True)                    

    
    nam_hoc_cua_tre = relationship('NamHoccuaTre', backref='nien_khoa', lazy=True)

    def __str__(self):
        return self.ten_nien_khoa


class TrangThaiHoaDonEnum(RoleEnum):
    CHUA_DONG = 1
    DA_DONG = 2



class HocPhi(BaseModel):
    ten_hoc_phi = Column(String(150), nullable=False)  
    thang = Column(Integer, nullable=False)
    nam = Column(Integer, nullable=False)
    tien_hoc_phi = Column(Float, nullable=False, default=0)
    tien_an = Column(Float, nullable=False, default=0)
    so_tien = Column(Float, nullable=False)            

    tre_id = Column(Integer, ForeignKey(Tre.id), nullable=False)
    tre = relationship('Tre', backref='ds_hoc_phi', lazy=True)

    hoa_don = relationship('HoaDon', backref='hoc_phi', uselist=False, lazy=True, cascade='all, delete-orphan')

    def __str__(self):
        return self.ten_hoc_phi



class HoaDon(BaseModel):
    ngay_lap_hd = Column(DateTime, default=datetime.now)
    ngay_thanh_toan = Column(DateTime, nullable=True)
    tong_tien = Column(Float, nullable=False)
    trang_thai = Column(Enum(TrangThaiHoaDonEnum), default=TrangThaiHoaDonEnum.CHUA_DONG)
    noi_dung_chuyen_khoan = Column(String(255))
    phuong_thuc = Column(String(50), default='Chuyển khoản')

    hoc_phi_id = Column(Integer, ForeignKey(HocPhi.id), nullable=False, unique=True)
    nguoi_thu_id = Column(Integer, ForeignKey(User.id), nullable=True)
    nguoi_thu = relationship('User', backref='ds_hoa_don_thu', lazy=True)


class PhieuSucKhoe(BaseModel):
    __tablename__ = 'phieu_suc_khoe'
    ngay_kham = Column(Date, nullable=False)
    lop_id = Column(Integer, ForeignKey(LopHoc.id), nullable=False)
    nien_khoa_id = Column(Integer, ForeignKey(NienKhoa.id), nullable=False)
    nguoi_kham_id = Column(Integer, ForeignKey(User.id), nullable=False)
    lop = relationship('LopHoc')
    nien_khoa = relationship('NienKhoa')
    nguoi_kham = relationship('User')
    chi_tiet = relationship('ChiTietSucKhoe', backref='phieu', cascade='all, delete-orphan')


class ChiTietSucKhoe(BaseModel):
    __tablename__ = 'chi_tiet_suc_khoe'
    phieu_id = Column(Integer, ForeignKey(PhieuSucKhoe.id), nullable=False)
    tre_id = Column(Integer, ForeignKey(Tre.id), nullable=False)
    can_nang = Column(Float, nullable=True)
    nhiet_do = Column(Float, nullable=True)
    ghi_chu = Column(String(500))
    tre = relationship('Tre')
    trang_thai_xu_ly = Column(Boolean, default=False, nullable=False)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        if not QuyDinh.query.first():
            db.session.add(QuyDinh(
                tien_an=35000,
                hoc_phi=1500000,
                si_so_toi_thieu=10,
                si_so_toi_da=25
            ))
            db.session.commit()
        print("Đã tạo bảng và dữ liệu QuyDinh mặc định thành công!")