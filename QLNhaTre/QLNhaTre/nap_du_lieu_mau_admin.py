
from datetime import date, datetime
from calendar import monthrange
import hashlib
from QLNhaTr_base import db, app
from QLNhaTr_base.models import (
    User, Tre, PhuHuynh, TrePhuHuynh, LopHoc, LopNienKhoa, NienKhoa,
    NamHoccuaTre, PhieuSucKhoe, ChiTietSucKhoe, HocPhi, HoaDon,
    TrangThaiHoaDonEnum, QuyDinh, UserRoleEnum
)

HO = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Phan', 'Võ', 'Đặng',
      'Bùi', 'Đỗ', 'Hồ', 'Dương', 'Mai', 'Lý', 'Trương', 'Đinh']

TEN = ['Minh An', 'Bảo Ngọc', 'Gia Huy', 'Khánh Linh', 'Tuấn Kiệt',
       'Mai Anh', 'Đức Minh', 'Ngọc Hà', 'Quốc Bảo', 'Thanh Trúc',
       'Anh Khoa', 'Diệu Nhi', 'Hải Đăng', 'Yến Nhi', 'Thiên Phúc',
       'Thảo Vy', 'Nhật Nam', 'Kim Ngân', 'Đăng Khoa', 'Phương Linh',
       'Bảo Long', 'Mỹ Duyên', 'Minh Quân', 'Gia Hân', 'Hoàng Anh',
       'Khánh An', 'Bảo Châu', 'Tuệ Lâm', 'Quỳnh Anh', 'Đức Anh']
DUONG = ['Lê Văn Sỹ', 'Nguyễn Văn Cừ', 'Cách Mạng Tháng Tám', 'Điện Biên Phủ',
         'Phan Văn Trị', 'Nguyễn Thị Minh Khai', 'Trần Hưng Đạo', 'Quang Trung']

def nap():
    if Tre.query.first() or PhuHuynh.query.first() or HocPhi.query.first():
        raise RuntimeError('Database đã có dữ liệu trẻ, phụ huynh hoặc học phí. Dừng để tránh trùng dữ liệu.')
    
    admin = User.query.filter_by(username='admin').first()
    password_hash = hashlib.md5('123'.encode('utf-8')).hexdigest()
    if admin is None:
        admin = User(full_name='Quản trị viên', username='admin',
                     password=password_hash, role=UserRoleEnum.ADMIN)
        db.session.add(admin)
    else:
        admin.password = password_hash
        admin.role = UserRoleEnum.ADMIN
    db.session.flush()
    uid = admin.id

    years = {}
    for y in (2024, 2025, 2026):
        label = f'{y}-{y+1}'
        obj = NienKhoa.query.filter_by(ten_nien_khoa=label).first()
        if not obj:
            obj = NienKhoa(ten_nien_khoa=label, nam_bat_dau=y, nam_ket_thuc=y+1)
            db.session.add(obj)
        years[y] = obj
    classes = {}
    for name in ('Mầm 1', 'Mầm 2', 'Chồi 1', 'Lá 1'):
        obj = LopHoc.query.filter_by(ten_lop=name).first()
        if not obj:
            obj = LopHoc(ten_lop=name, si_so_toi_da=25)
            db.session.add(obj)
        classes[name] = obj
    db.session.flush()

    groups = {
        2024: {
            'Mầm 1': range(0, 10),
            'Mầm 2': range(10, 24),
            'Chồi 1': range(24, 41),
            'Lá 1': range(41, 61)
        },
        2025: {
            'Mầm 1': range(0, 12),
            'Mầm 2': range(12, 28),
            'Chồi 1': range(28, 46),
            'Lá 1': range(46, 68)
        },
        2026: {
            'Mầm 1': [0, 2, 4, 6, 8, 10, 12, 14, 1, 3],
            'Mầm 2': [16, 18, 20, 22, 5, 7, 9, 11, 13, 15, 17, 19],
            'Chồi 1': [24, 26, 28, 30, 32, 34, 21, 23, 25, 27, 29, 31, 33, 35, 37],
            'Lá 1': [36, 38, 40, 42, 44, 46, 39, 41, 43, 45, 47, 49, 51, 53, 55, 57, 59, 61]

        }
    }
    kids = []
    for i in range(72):
        name = f'{HO[i % len(HO)]} {TEN[i % len(TEN)]}'
        
        birth_year = 2021 + (i % 3)
        address = f'{10+i} {DUONG[i % 8]}, TP. Hồ Chí Minh'
        kid = Tre(ho_ten=name, ngay_sinh=date(birth_year, i % 12 + 1, i % 27 + 1),
                  gioi_tinh='Nam' if i % 5 in (0, 1, 2) else 'Nữ', dia_chi=address)
        kids.append(kid)
        db.session.add(kid)
    db.session.flush()

    def parent(i, suffix, phone_index=None):
        if phone_index is None:
            phone_index = i

        return PhuHuynh(
            ho_ten=f'{HO[i % 8]} {suffix}',
            so_dien_thoai=f'09{phone_index + 1:08d}',
            email=f'phuhuynh{phone_index + 1}@example.com',
            dia_chi=kids[i].dia_chi
        )
    
    for i in range(len(kids)):
        if i in (1, 25):
            continue
        p = parent(i, 'Văn An')
        db.session.add(p)
        db.session.flush()
        db.session.add(TrePhuHuynh(tre_id=kids[i].id, phu_huynh_id=p.id, la_nguoi_dai_dien=True))
        if i in (0, 24):
            other = i + 1
            db.session.add(TrePhuHuynh(tre_id=kids[other].id, phu_huynh_id=p.id, la_nguoi_dai_dien=True))
        
        if i % 3 != 0:
            q = parent(i, 'Thị Lan', i + 100)
            db.session.add(q)
            db.session.flush()
            db.session.add(TrePhuHuynh(tre_id=kids[i].id, phu_huynh_id=q.id, la_nguoi_dai_dien=False))

    members = {}
    for y, class_groups in groups.items():
        for name, indices in class_groups.items():
            lop, nk = classes[name], years[y]
            if not LopNienKhoa.query.filter_by(lop_id=lop.id, nien_khoa_id=nk.id).first():
                db.session.add(LopNienKhoa(lop_id=lop.id, nien_khoa_id=nk.id))
            members[y, name] = list(indices)
            for i in indices:
                db.session.add(NamHoccuaTre(
                    lop_id=lop.id, nien_khoa_id=nk.id, tre_id=kids[i].id,
                    ngay_ghi_nhan=datetime(y, 9, 5, 8),
                    ngay_ket_thuc=datetime(y+1, 5, 31, 17) if y < 2026 else None))

    for y, months in {2024:[9,12,3], 2025:[9,11,2,4], 2026:[9,10,11,12]}.items():
        for j, month in enumerate(months):
            calendar_year = y if month >= 9 else y+1
            for ci, name in enumerate(classes):
                ph = PhieuSucKhoe(ngay_kham=date(calendar_year, month, 10),
                                  lop_id=classes[name].id, nien_khoa_id=years[y].id,
                                  nguoi_kham_id=uid)
                db.session.add(ph)
                db.session.flush()
                for k, i in enumerate(members[y,name]):
                    fever = (i+j+ci) % 9 == 0
                    handled = fever and (i+j) % 2 == 0
                    db.session.add(ChiTietSucKhoe(
                        phieu_id=ph.id, tre_id=kids[i].id,
                        can_nang=round(12.5+(i%15)*0.5+(y-2024)*0.8+j*0.2, 1),
                        nhiet_do=38.2 if fever else 36.5+(i%6)*0.1,
                        ghi_chu=('Đã nghỉ ngơi, liên hệ phụ huynh' if handled else
                                 'Cần hỗ trợ, theo dõi thêm' if fever else
                                 'Sức khỏe bình thường' if i%4 else 'Ăn ít, cần theo dõi'),
                        trang_thai_xu_ly=handled))

    for y, months in {2024:[9,10,11,12,3,4], 2025:[9,10,11,12,2,3,4], 2026:[9,10,11,12]}.items():
        for month in months:
            cy = y if month >= 9 else y+1
            for ci, name in enumerate(classes):
                for i in members[y, name]:
                    if (i + month) % 5 == 0:
                        meal = 0
                    else:
                        so_ngay_an = 15 + (i + month + ci) % 8
                        meal = 35000 * so_ngay_an
                    hp = HocPhi(ten_hoc_phi=f'Học phí tháng {month}/{cy}',
                                thang=month, nam=cy, tien_hoc_phi=1500000,
                                tien_an=meal, so_tien=1500000+meal, tre_id=kids[i].id)
                    db.session.add(hp)
                    db.session.flush()
                    ty_le_dong = {
                        'Mầm 1': 90,
                        'Mầm 2': 75,
                        'Chồi 1': 60,
                        'Lá 1': 45
                    }

                    paid = (i * 17 + month * 13 + y) % 100 < ty_le_dong[name]
                    day = 5+i%20
                    db.session.add(HoaDon(
                        hoc_phi_id=hp.id, nguoi_thu_id=uid,
                        ngay_lap_hd=datetime(cy, month, 1, 8),
                        ngay_thanh_toan=datetime(cy, month, day, 9, i%60) if paid else None,
                        tong_tien=hp.so_tien,
                        trang_thai=TrangThaiHoaDonEnum.DA_DONG if paid else TrangThaiHoaDonEnum.CHUA_DONG,
                        noi_dung_chuyen_khoan=f'HP {month}/{cy} {kids[i].ho_ten}' if paid else None,
                        phuong_thuc='Tiền mặt' if i%3 == 0 else 'Chuyển khoản'))
    if not QuyDinh.query.first():
        db.session.add(QuyDinh(tien_an=35000, hoc_phi=1500000, si_so_toi_thieu=10, si_so_toi_da=25))
    db.session.commit()
    for model in (Tre, PhuHuynh, TrePhuHuynh, LopHoc, NienKhoa, NamHoccuaTre, PhieuSucKhoe, ChiTietSucKhoe, HocPhi, HoaDon):
        print(f'{model.__tablename__}: {model.query.count()}')
    print('Tài khoản admin: admin / 123')

if __name__ == '__main__':
    with app.app_context():
        try:
            nap()
        except Exception as e:
            db.session.rollback()
            print(f'Không nạp dữ liệu: {e}')
            raise
