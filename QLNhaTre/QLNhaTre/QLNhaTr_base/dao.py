from QLNhaTr_base.models import (
    User, Tre, PhuHuynh, TrePhuHuynh, LopHoc,
    NamHoccuaTre, QuyDinh, NienKhoa, LopNienKhoa,
    HocPhi, HoaDon, TrangThaiHoaDonEnum, PhieuSucKhoe, ChiTietSucKhoe
)
from QLNhaTr_base import db
import hashlib
import cloudinary
import cloudinary.uploader
from datetime import datetime
from sqlalchemy import func


def authenticate(username, password):
    password = str(hashlib.md5(password.strip().encode('utf-8')).hexdigest())

    return User.query.filter(User.username == username.strip(), User.password == password).first()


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
        kw = f"%{kw.strip()}%"
        query = query.filter(Tre.ho_ten.ilike(kw))
    return query.order_by(Tre.id.desc()).all()


def get_tre_by_id(tre_id):
    return Tre.query.get(int(tre_id))



def find_duplicate_tre(ho_ten, ngay_sinh, gioi_tinh, dia_chi="", exclude_id=None):
    
    ngay_sinh_date = datetime.strptime(ngay_sinh, "%Y-%m-%d").date() if isinstance(ngay_sinh, str) else ngay_sinh
    query = Tre.query.filter(
        func.lower(func.trim(Tre.ho_ten)) == ho_ten.strip().lower(),
        Tre.ngay_sinh == ngay_sinh_date,
        func.lower(func.trim(Tre.gioi_tinh)) == gioi_tinh.strip().lower(),
        func.lower(func.trim(func.coalesce(Tre.dia_chi, ""))) == (dia_chi or "").strip().lower()
    )
    if exclude_id:
        query = query.filter(Tre.id != int(exclude_id))
    return query.order_by(Tre.id).all()


def find_duplicate_phu_huynh(ho_ten, so_dien_thoai):
    
    return PhuHuynh.query.filter(
        func.lower(func.trim(PhuHuynh.ho_ten)) == ho_ten.strip().lower(),
        PhuHuynh.so_dien_thoai == so_dien_thoai.strip()
    ).order_by(PhuHuynh.id).all()


def find_possible_duplicate_tre(ho_ten, ngay_sinh, gioi_tinh):
    
    ngay_sinh_date = datetime.strptime(ngay_sinh, "%Y-%m-%d").date() if isinstance(ngay_sinh, str) else ngay_sinh
    return Tre.query.filter(
        func.lower(func.trim(Tre.ho_ten)) == ho_ten.strip().lower(),
        Tre.ngay_sinh == ngay_sinh_date,
        func.lower(func.trim(Tre.gioi_tinh)) == gioi_tinh.strip().lower()
    ).order_by(Tre.id).all()


def save_tre_with_parents(tre_data, parents_data):
    




    
    if tre_data.get("action") == "existing" and tre_data.get("existing_id"):
        tre = Tre.query.get(int(tre_data["existing_id"]))
        if not tre:
            raise ValueError("Không tìm thấy hồ sơ trẻ đã chọn.")
    else:
        tre = Tre(
            ho_ten=tre_data["ho_ten"].strip(),
            ngay_sinh=datetime.strptime(tre_data["ngay_sinh"], "%Y-%m-%d").date(),
            gioi_tinh=tre_data["gioi_tinh"],
            dia_chi=(tre_data.get("dia_chi") or "").strip() or None
        )
        db.session.add(tre)
        db.session.flush()

    
    for p in parents_data:
        if not p.get("ho_ten") and not p.get("existing_id"):
            continue

        if p.get("action") == "existing" and p.get("existing_id"):
            phu_huynh = PhuHuynh.query.get(int(p["existing_id"]))
            if not phu_huynh:
                raise ValueError("Không tìm thấy hồ sơ phụ huynh đã chọn.")
        else:
            phu_huynh = PhuHuynh(
                ho_ten=p["ho_ten"].strip(),
                so_dien_thoai=p["so_dien_thoai"].strip(),
                email=(p.get("email") or "").strip() or None,
                dia_chi=(p.get("dia_chi") or "").strip() or None
            )
            db.session.add(phu_huynh)
            db.session.flush()

        
        if p.get("la_nguoi_dai_dien"):
            for old_link in tre.phu_huynh:
                old_link.la_nguoi_dai_dien = False
        existed_link = TrePhuHuynh.query.filter_by(
            tre_id=tre.id,
            phu_huynh_id=phu_huynh.id
        ).first()
        if existed_link:
            existed_link.la_nguoi_dai_dien = bool(p.get("la_nguoi_dai_dien", False))
        else:
            db.session.add(TrePhuHuynh(
                tre_id=tre.id,
                phu_huynh_id=phu_huynh.id,
                la_nguoi_dai_dien=bool(p.get("la_nguoi_dai_dien", False))
            ))

    db.session.commit()
    return tre

def update_tre(tre_id, ho_ten, ngay_sinh, gioi_tinh, dia_chi=""):
    t = get_tre_by_id(tre_id)
    if t:
        t.ho_ten = ho_ten.strip()
        t.ngay_sinh = datetime.strptime(ngay_sinh, "%Y-%m-%d").date()
        t.gioi_tinh = gioi_tinh
        t.dia_chi = dia_chi.strip() or None
        db.session.commit()
    return t


def update_tre_with_parents(tre_id, child_data, parents_data):
    
    tre = get_tre_by_id(tre_id)
    if not tre:
        raise ValueError("Không tìm thấy hồ sơ trẻ.")

    tre.ho_ten = child_data['ho_ten'].strip()
    tre.ngay_sinh = datetime.strptime(child_data['ngay_sinh'], '%Y-%m-%d').date()
    tre.gioi_tinh = child_data['gioi_tinh']
    tre.dia_chi = (child_data.get('dia_chi') or '').strip() or None

    current_links = {link.phu_huynh_id: link for link in tre.phu_huynh}
    kept_parent_ids = set()
    for parent_data in parents_data:
        parent_id = parent_data.get('id')
        parent = None
        if parent_id:
            parent_id = int(parent_id)
            if parent_id not in current_links:
                raise ValueError("Thông tin phụ huynh không thuộc hồ sơ trẻ này.")
            parent = current_links[parent_id].phu_huynh
        if parent is None:
            parent = PhuHuynh(
                ho_ten=parent_data['ho_ten'].strip(),
                so_dien_thoai=parent_data['so_dien_thoai'].strip(),
                email=(parent_data.get('email') or '').strip() or None,
                dia_chi=(child_data.get('dia_chi') or '').strip() or None
            )
            db.session.add(parent)
            db.session.flush()
            link = TrePhuHuynh(tre_id=tre.id, phu_huynh_id=parent.id)
            db.session.add(link)
        else:
            link = current_links[parent.id]
            parent.ho_ten = parent_data['ho_ten'].strip()
            parent.so_dien_thoai = parent_data['so_dien_thoai'].strip()
            parent.email = (parent_data.get('email') or '').strip() or None
            parent.dia_chi = (child_data.get('dia_chi') or '').strip() or None
        link.la_nguoi_dai_dien = bool(parent_data.get('la_nguoi_dai_dien'))
        kept_parent_ids.add(parent.id)

    removed_ids = set(current_links) - kept_parent_ids
    for parent_id in removed_ids:
        db.session.delete(current_links[parent_id])
        db.session.flush()
        if not TrePhuHuynh.query.filter_by(phu_huynh_id=parent_id).first():
            parent = db.session.get(PhuHuynh, parent_id)
            if parent:
                db.session.delete(parent)

    db.session.commit()
    return tre

def delete_tre(tre_id):
    
    tre = get_tre_by_id(tre_id)
    if not tre:
        return False

    try:
        parent_ids = [link.phu_huynh_id for link in tre.phu_huynh]
        ChiTietSucKhoe.query.filter_by(tre_id=tre.id).delete(synchronize_session=False)
        NamHoccuaTre.query.filter_by(tre_id=tre.id).delete(synchronize_session=False)
        for hp in HocPhi.query.filter_by(tre_id=tre.id).all():
            if hp.hoa_don:
                db.session.delete(hp.hoa_don)
            db.session.delete(hp)
        db.session.delete(tre)
        db.session.flush()

        for parent_id in parent_ids:
            still_linked = TrePhuHuynh.query.filter_by(phu_huynh_id=parent_id).first()
            if not still_linked:
                parent = db.session.get(PhuHuynh, parent_id)
                if parent:
                    db.session.delete(parent)
        db.session.commit()
        return True
    except Exception:
        db.session.rollback()
        raise




def get_lop_by_name(ten_lop):
    return LopHoc.query.filter(func.lower(func.trim(LopHoc.ten_lop)) == ten_lop.strip().lower()).first()


def check_existing_lop(ten_lop, nien_khoa_id=None):
    
    lop = get_lop_by_name(ten_lop)
    if not lop:
        return None
    if nien_khoa_id is None:
        return lop
    return LopNienKhoa.query.filter_by(lop_id=lop.id, nien_khoa_id=int(nien_khoa_id)).first()


def ensure_lop_nien_khoa(lop_id, nien_khoa_id):
    relation = LopNienKhoa.query.filter_by(lop_id=int(lop_id), nien_khoa_id=int(nien_khoa_id)).first()
    if not relation:
        db.session.add(LopNienKhoa(lop_id=int(lop_id), nien_khoa_id=int(nien_khoa_id)))
    return relation


def is_tre_in_any_lop(tre_id, nien_khoa_id):
    return NamHoccuaTre.query.filter_by(
        tre_id=int(tre_id), nien_khoa_id=int(nien_khoa_id), ngay_ket_thuc=None
    ).first()


def get_lop_draft_by_id(lop_id, nien_khoa_id):
    
    lop = LopHoc.query.get(int(lop_id))
    nk = get_nien_khoa_by_id(nien_khoa_id)
    if not lop or not nk:
        return None
    relation = LopNienKhoa.query.filter_by(lop_id=lop.id, nien_khoa_id=nk.id).first()
    if not relation and not NamHoccuaTre.query.filter_by(lop_id=lop.id, nien_khoa_id=nk.id).first():
        return None

    records = NamHoccuaTre.query.filter_by(
        lop_id=lop.id,
        nien_khoa_id=nk.id
    ).filter(NamHoccuaTre.ngay_ket_thuc.is_(None)).all()

    ds_tre = []
    for r in records:
        tre = r.tre
        ph_ho_ten, ph_sdt = '', ''
        if tre.phu_huynh:
            link = next((l for l in tre.phu_huynh if l.la_nguoi_dai_dien), tre.phu_huynh[0])
            ph_ho_ten = link.phu_huynh.ho_ten
            ph_sdt = link.phu_huynh.so_dien_thoai

        ds_tre.append({
            'uid': f"existing-{tre.id}",
            'action': 'existing',
            'existing_id': tre.id,
            'ho_ten': tre.ho_ten,
            'ngay_sinh': tre.ngay_sinh.strftime('%Y-%m-%d'),
            'gioi_tinh': tre.gioi_tinh,
            'dia_chi': tre.dia_chi or '',
            'ph_ho_ten': ph_ho_ten,
            'ph_sdt': ph_sdt
        })

    return {
        'editing_lop_id': lop.id,
        'ten_lop': lop.ten_lop,
        'nien_khoa_id': nk.id,
        'ten_nien_khoa': nk.ten_nien_khoa,
        'ds_tre': ds_tre
    }

def get_all_nien_khoa():
    
    return NienKhoa.query.order_by(NienKhoa.ten_nien_khoa.desc()).all()


def get_nien_khoa_by_id(nien_khoa_id):
    return NienKhoa.query.get(int(nien_khoa_id))


def get_nien_khoa_start_year(nien_khoa):
    if nien_khoa.nam_bat_dau:
        return int(nien_khoa.nam_bat_dau)
    try:
        return int(nien_khoa.ten_nien_khoa[:4])
    except (TypeError, ValueError):
        return datetime.now().year


def get_lops_by_nien_khoa(nien_khoa_id):
    
    if not nien_khoa_id:
        return []
    relation_ids = {row[0] for row in db.session.query(LopNienKhoa.lop_id).filter_by(
        nien_khoa_id=int(nien_khoa_id)
    ).all()}
    legacy_ids = db.session.query(NamHoccuaTre.lop_id).filter_by(
        nien_khoa_id=int(nien_khoa_id)
    ).distinct().all()
    relation_ids.update(row[0] for row in legacy_ids)
    lops = (LopHoc.query.filter(LopHoc.id.in_(relation_ids))
            .order_by(LopHoc.id.desc()).all()) if relation_ids else []
    result = []
    for lop in lops:
        count = NamHoccuaTre.query.filter_by(
            lop_id=lop.id, nien_khoa_id=int(nien_khoa_id), ngay_ket_thuc=None
        ).count()
        result.append({'id': lop.id, 'ten_lop': lop.ten_lop,
                       'si_so': count, 'si_so_toi_da': lop.si_so_toi_da})
    return result

def save_or_update_lop(ten_lop, nien_khoa_id, draft_list, editing_lop_id=None):
    
    qd = get_quy_dinh()
    if editing_lop_id:
        lop = LopHoc.query.get(int(editing_lop_id))
        if not lop:
            raise ValueError("Không tìm thấy lớp cần chỉnh sửa.")
        lop.ten_lop = ten_lop.strip()
        lop.si_so_toi_da = qd.si_so_toi_da
    else:
        lop = get_lop_by_name(ten_lop)
        if lop is None:
            lop = LopHoc(ten_lop=ten_lop.strip(), si_so_toi_da=qd.si_so_toi_da)
            db.session.add(lop)
            db.session.flush()
    ensure_lop_nien_khoa(lop.id, nien_khoa_id)

    existing = {
        row.tre_id: row
        for row in NamHoccuaTre.query.filter_by(
            lop_id=lop.id, nien_khoa_id=int(nien_khoa_id)
        ).filter(NamHoccuaTre.ngay_ket_thuc.is_(None)).all()
    }
    desired_ids = set()

    for item in draft_list:
        if item.get('action') == 'existing' and item.get('existing_id'):
            tre = db.session.get(Tre, int(item['existing_id']))
            if not tre:
                raise ValueError("Một hồ sơ trẻ trong danh sách không còn tồn tại.")
        else:
            tre = Tre(
                ho_ten=item['ho_ten'].strip(),
                ngay_sinh=datetime.strptime(item['ngay_sinh'], '%Y-%m-%d').date(),
                gioi_tinh=item['gioi_tinh'],
                dia_chi=(item.get('dia_chi') or '').strip() or None
            )
            db.session.add(tre)
            db.session.flush()

            parent_specs = [{
                'name': item.get('ph1_ho_ten') or item.get('ph_ho_ten', ''),
                'phone': item.get('ph1_sdt') or item.get('ph_sdt', ''),
                'email': item.get('ph1_email', ''), 'representative': True
            }]
            if item.get('ph2_ho_ten') and item.get('ph2_sdt'):
                parent_specs.append({
                    'name': item['ph2_ho_ten'], 'phone': item['ph2_sdt'],
                    'email': item.get('ph2_email', ''), 'representative': False
                })
            for spec in parent_specs:
                parent = PhuHuynh.query.filter(
                    func.lower(func.trim(PhuHuynh.ho_ten)) == spec['name'].strip().lower(),
                    PhuHuynh.so_dien_thoai == spec['phone'].strip()
                ).first()
                if not parent:
                    parent = PhuHuynh(
                        ho_ten=spec['name'].strip(),
                        so_dien_thoai=spec['phone'].strip(),
                        email=(spec.get('email') or '').strip() or None,
                        dia_chi=(item.get('dia_chi') or '').strip() or None
                    )
                    db.session.add(parent)
                    db.session.flush()
                if not TrePhuHuynh.query.filter_by(tre_id=tre.id, phu_huynh_id=parent.id).first():
                    db.session.add(TrePhuHuynh(
                        tre_id=tre.id, phu_huynh_id=parent.id,
                        la_nguoi_dai_dien=spec['representative']
                    ))

        if tre.id in desired_ids:
            raise ValueError("Một hồ sơ trẻ đang bị thêm lặp trong danh sách lớp.")
        desired_ids.add(tre.id)

    
    for tre_id, row in existing.items():
        if tre_id not in desired_ids:
            row.ngay_ket_thuc = datetime.now()
    for tre_id in desired_ids - set(existing):
        db.session.add(NamHoccuaTre(
            nien_khoa_id=int(nien_khoa_id), lop_id=lop.id, tre_id=tre_id
        ))

    db.session.commit()
    return lop

def get_quy_dinh():
    
    qd = QuyDinh.query.first()
    if not qd:
        qd = QuyDinh(tien_an=35000, hoc_phi=1500000, si_so_toi_thieu=10, si_so_toi_da=25)
        db.session.add(qd)
        db.session.commit()
    return qd



def get_quy_dinh_hien_tai():
    qd = QuyDinh.query.order_by(QuyDinh.id.desc()).first()
    if not qd:
        qd = QuyDinh(tien_an=500000, hoc_phi=1500000, si_so_toi_thieu=10, si_so_toi_da=25)
        db.session.add(qd)
        db.session.commit()
    return qd


def get_tre_theo_lop(lop_id, nien_khoa_id):
    records = (NamHoccuaTre.query.filter_by(lop_id=int(lop_id), nien_khoa_id=int(nien_khoa_id), ngay_ket_thuc=None)
               .order_by(NamHoccuaTre.tre_id).all())
    return [record.tre for record in records]


def get_hoc_phi_theo_nam_hoc(nam_hoc, lop_id=None, nien_khoa_id=None):
    query = HocPhi.query.join(Tre)
    if lop_id and nien_khoa_id:
        child_ids = db.session.query(NamHoccuaTre.tre_id).filter_by(
            lop_id=int(lop_id), nien_khoa_id=int(nien_khoa_id)
        )
        query = query.filter(HocPhi.tre_id.in_(child_ids))
    return query.filter(HocPhi.nam == int(nam_hoc)).order_by(HocPhi.id.desc()).all()


def tao_phieu_hoc_phi_cho_lop(lop_id, nien_khoa_id, co_an=False):
    
    qd = get_quy_dinh_hien_tai()
    nk = get_nien_khoa_by_id(nien_khoa_id)
    if not nk:
        return 0, 0, "Niên khóa không tồn tại."
    nam = get_nien_khoa_start_year(nk)
    memberships = NamHoccuaTre.query.filter_by(
        lop_id=int(lop_id), nien_khoa_id=int(nien_khoa_id)
    ).all()
    if not memberships:
        return 0, 0, "Lớp này chưa có trẻ trong niên khóa đã chọn."

    created = skipped = 0
    try:
        for membership in memberships:
            tre_id = membership.tre_id
            if HocPhi.query.filter_by(tre_id=tre_id, nam=nam).first():
                skipped += 1
                continue
            tien_hoc_phi = float(qd.hoc_phi)
            tien_an = float(qd.tien_an) if co_an else 0.0
            total = tien_hoc_phi + tien_an
            hp = HocPhi(
                ten_hoc_phi=f"Học phí niên khóa {nk.ten_nien_khoa}",
                tre_id=tre_id, thang=0, nam=nam,
                tien_hoc_phi=tien_hoc_phi, tien_an=tien_an, so_tien=total
            )
            db.session.add(hp)
            db.session.flush()
            db.session.add(HoaDon(
                hoc_phi_id=hp.id, tong_tien=total,
                trang_thai=TrangThaiHoaDonEnum.CHUA_DONG,
                noi_dung_chuyen_khoan=f"HOC PHI {nk.ten_nien_khoa} TRE {tre_id}"
            ))
            created += 1
        db.session.commit()
        return created, skipped, f"Đã lập {created} phiếu; bỏ qua {skipped} trẻ đã có phiếu."
    except Exception:
        db.session.rollback()
        raise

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


def get_hoa_don_by_id(hoa_don_id):
    return HoaDon.query.get(int(hoa_don_id))


def xac_nhan_dong_hoc_phi(hoa_don_id, nguoi_thu_id, phuong_thuc='Chuyển khoản'):
    hd = get_hoa_don_by_id(hoa_don_id)
    if hd:
        hd.trang_thai = TrangThaiHoaDonEnum.DA_DONG
        hd.ngay_thanh_toan = datetime.now()
        hd.nguoi_thu_id = nguoi_thu_id
        hd.phuong_thuc = phuong_thuc
        db.session.commit()
        return hd
    return None

def get_phieu_suc_khoe(phieu_id):
    from QLNhaTr_base.models import PhieuSucKhoe
    return db.session.get(PhieuSucKhoe, phieu_id)


def get_ds_phieu_suc_khoe(nk_id=None, lop_id=None):
    from QLNhaTr_base.models import PhieuSucKhoe

    query = PhieuSucKhoe.query

    if nk_id:
        query = query.filter(
            PhieuSucKhoe.nien_khoa_id == nk_id
        )

    if lop_id:
        query = query.filter(
            PhieuSucKhoe.lop_id == lop_id
        )

    return query.order_by(
        PhieuSucKhoe.ngay_kham.desc()
    ).all()

def get_all_lop():
    from QLNhaTr_base.models import LopHoc

    return LopHoc.query.order_by(LopHoc.ten_lop).all()

def luu_phieu_suc_khoe(lop_id, nien_khoa_id, ngay_kham, nguoi_kham_id, ket_qua):
    
    from QLNhaTr_base.models import PhieuSucKhoe, ChiTietSucKhoe

    try:
        phieu = PhieuSucKhoe(
            ngay_kham=ngay_kham,
            lop_id=lop_id,
            nien_khoa_id=nien_khoa_id,
            nguoi_kham_id=nguoi_kham_id
        )
        db.session.add(phieu)
        db.session.flush()  

        for item in ket_qua:
            db.session.add(ChiTietSucKhoe(
                phieu_id=phieu.id,
                tre_id=item['tre_id'],
                can_nang=float(item['can_nang']) if item.get('can_nang') not in (None, '') else None,
                nhiet_do=float(item['nhiet_do']) if item.get('nhiet_do') not in (None, '') else None,
                ghi_chu=(item.get('ghi_chu') or '').strip() or None,
                trang_thai_xu_ly=bool(item.get('trang_thai_xu_ly', False))
            ))

        db.session.commit()
        return phieu.id
    except Exception:
        db.session.rollback()
        raise
