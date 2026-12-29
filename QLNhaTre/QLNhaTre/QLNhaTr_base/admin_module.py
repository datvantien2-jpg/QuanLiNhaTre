
from datetime import datetime, timedelta
from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from QLNhaTr_base import db
from QLNhaTr_base.models import (
    User, UserRoleEnum, Tre, LopHoc, LopNienKhoa, NamHoccuaTre, QuyDinh, NienKhoa, HoaDon, HocPhi
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != UserRoleEnum.ADMIN:
            return render_template("admin/403.html"), 403
        return view(*args, **kwargs)
    return wrapped


def _get_or_create_rule():
    rule = QuyDinh.query.order_by(QuyDinh.id.desc()).first()
    if rule is None:
        rule = QuyDinh()
        db.session.add(rule)
        db.session.commit()
    return rule


@admin_bp.route("/")
@admin_required
def dashboard():
    total_children = db.session.query(func.count(Tre.id)).scalar() or 0
    total_teachers = (db.session.query(func.count(User.id))
                      .filter(User.role == UserRoleEnum.GIAO_VIEN).scalar() or 0)
    total_classes = db.session.query(func.count(LopHoc.id)).scalar() or 0
    rule = QuyDinh.query.order_by(QuyDinh.id.desc()).first()
    return render_template(
        "admin/dashboard.html", total_children=total_children,
        total_teachers=total_teachers, total_classes=total_classes, rule=rule
    )


def _statistics_range(period, year, quarter, month):
    if period == "month":
        start = datetime(year, month, 1)
        end = datetime(year + (month == 12), 1 if month == 12 else month + 1, 1)
    elif period == "quarter":
        first_month = (quarter - 1) * 3 + 1
        start = datetime(year, first_month, 1)
        end = datetime(year + (quarter == 4), 1 if quarter == 4 else first_month + 3, 1)
    else:
        start, end = datetime(year, 1, 1), datetime(year + 1, 1, 1)
    return start, end


@admin_bp.route("/thong-ke")
@admin_required
def thong_ke():
    period = request.args.get("period", "year")
    if period not in ("year", "quarter", "month"):
        period = "year"
    year = request.args.get("year", datetime.now().year, type=int)
    quarter = min(4, max(1, request.args.get("quarter", 1, type=int)))
    month = min(12, max(1, request.args.get("month", datetime.now().month, type=int)))
    lop_id = request.args.get("lop_id", type=int)
    start, end = _statistics_range(period, year, quarter, month)

    class_period = request.args.get("class_period", "year")
    if class_period not in ("year", "quarter", "month"):
        class_period = "year"
    class_year = request.args.get("class_year", datetime.now().year, type=int)
    class_quarter = min(4, max(1, request.args.get("class_quarter", 1, type=int)))
    class_month = min(12, max(1, request.args.get("class_month", datetime.now().month, type=int)))
    class_start, class_end = _statistics_range(class_period, class_year, class_quarter, class_month)

    gender_query = (db.session.query(Tre.gioi_tinh, func.count(func.distinct(Tre.id)))
        .join(NamHoccuaTre, NamHoccuaTre.tre_id == Tre.id)
        .filter(NamHoccuaTre.ngay_ghi_nhan < end,
                (NamHoccuaTre.ngay_ket_thuc.is_(None) | (NamHoccuaTre.ngay_ket_thuc >= start))))
    if lop_id:
        gender_query = gender_query.filter(NamHoccuaTre.lop_id == lop_id)
    gender_rows = gender_query.group_by(Tre.gioi_tinh).all()

    class_rows = (db.session.query(LopHoc.ten_lop, func.count(func.distinct(Tre.id)))
        .join(NamHoccuaTre, NamHoccuaTre.lop_id == LopHoc.id)
        .join(Tre, Tre.id == NamHoccuaTre.tre_id)
        .filter(NamHoccuaTre.ngay_ghi_nhan < class_end,
                (NamHoccuaTre.ngay_ket_thuc.is_(None) | (NamHoccuaTre.ngay_ket_thuc >= class_start)))
        .group_by(LopHoc.id, LopHoc.ten_lop).order_by(LopHoc.ten_lop).all())

    fee_query = (db.session.query(func.sum(HoaDon.tong_tien))
        .join(HocPhi, HoaDon.hoc_phi_id == HocPhi.id)
        .filter(HoaDon.ngay_lap_hd >= start, HoaDon.ngay_lap_hd < end))
    if lop_id:
        child_ids = db.session.query(NamHoccuaTre.tre_id).filter(
            NamHoccuaTre.lop_id == lop_id,
            NamHoccuaTre.ngay_ghi_nhan < end,
            (NamHoccuaTre.ngay_ket_thuc.is_(None) | (NamHoccuaTre.ngay_ket_thuc >= start))
        )
        fee_query = fee_query.filter(HocPhi.tre_id.in_(child_ids))
    fee_total = float(fee_query.scalar() or 0)

    if period == "month":
        bucket_expr = func.day(HoaDon.ngay_lap_hd)
        bucket_labels = [str(i) for i in range(1, (end - start).days + 1)]
    elif period == "quarter":
        bucket_expr = func.month(HoaDon.ngay_lap_hd)
        first = (quarter - 1) * 3 + 1
        bucket_labels = [str(i) for i in range(first, first + 3)]
    else:
        bucket_expr = func.month(HoaDon.ngay_lap_hd)
        bucket_labels = [str(i) for i in range(1, 13)]
    fee_rows_query = (db.session.query(bucket_expr, func.sum(HoaDon.tong_tien))
        .join(HocPhi, HoaDon.hoc_phi_id == HocPhi.id)
        .filter(HoaDon.ngay_lap_hd >= start, HoaDon.ngay_lap_hd < end))
    if lop_id:
        child_ids = db.session.query(NamHoccuaTre.tre_id).filter(
            NamHoccuaTre.lop_id == lop_id,
            NamHoccuaTre.ngay_ghi_nhan < end,
            (NamHoccuaTre.ngay_ket_thuc.is_(None) | (NamHoccuaTre.ngay_ket_thuc >= start))
        )
        fee_rows_query = fee_rows_query.filter(HocPhi.tre_id.in_(child_ids))
    fee_map = {int(k): float(v or 0) for k, v in fee_rows_query.group_by(bucket_expr).all()}
    fee_values = [fee_map.get(int(label), 0) for label in bucket_labels]

    return render_template(
        "admin/thong_ke.html", ds_lop=LopHoc.query.order_by(LopHoc.ten_lop).all(),
        lop_id=lop_id, period=period, year=year, quarter=quarter, month=month,
        class_period=class_period, class_year=class_year,
        class_quarter=class_quarter, class_month=class_month,
        gender_labels=[str(x[0]) for x in gender_rows], gender_values=[int(x[1]) for x in gender_rows],
        class_labels=[x[0] for x in class_rows], class_values=[int(x[1]) for x in class_rows],
        fee_labels=bucket_labels, fee_values=fee_values, fee_total=fee_total,
        start_date=start.date().isoformat(), end_date=(end - timedelta(days=1)).date().isoformat(),
        class_start_date=class_start.date().isoformat(), class_end_date=(class_end - timedelta(days=1)).date().isoformat()
    )


@admin_bp.route("/quy-dinh", methods=["GET", "POST"])
@admin_required
def quy_dinh():
    rule = _get_or_create_rule()
    if request.method == "POST":
        try:
            rule.tien_an = float(request.form.get("tien_an", rule.tien_an))
            rule.hoc_phi = float(request.form.get("hoc_phi", rule.hoc_phi))
            rule.si_so_toi_thieu = int(request.form.get("si_so_toi_thieu", rule.si_so_toi_thieu))
            rule.si_so_toi_da = int(request.form.get("si_so_toi_da", rule.si_so_toi_da))
            if min(rule.tien_an, rule.hoc_phi) < 0 or rule.si_so_toi_thieu < 0 or rule.si_so_toi_da < rule.si_so_toi_thieu:
                raise ValueError("Giá trị quy định không hợp lệ.")
            db.session.commit()
            flash("Đã cập nhật quy định.", "success")
            return redirect(url_for("admin.quy_dinh"))
        except (TypeError, ValueError):
            db.session.rollback()
            flash("Vui lòng nhập số hợp lệ; sĩ số tối đa phải lớn hơn hoặc bằng sĩ số tối thiểu.", "danger")
            rule = QuyDinh.query.order_by(QuyDinh.id.desc()).first()
    return render_template("admin/quy_dinh.html", rule=rule)



@admin_bp.route("/quan-li-du-lieu")
@admin_required
def quan_li_du_lieu():
    ds_nien_khoa = NienKhoa.query.order_by(NienKhoa.id.desc()).all()
    ds_lop = (LopNienKhoa.query.join(LopHoc).join(NienKhoa)
              .order_by(NienKhoa.id.desc(), LopHoc.ten_lop).all())
    return render_template(
        "admin/quan_li_du_lieu.html",
        ds_nien_khoa=ds_nien_khoa,
        ds_lop=ds_lop,
    )



@admin_bp.route("/nien-khoa/luu", methods=["POST"])
@admin_required
def luu_nien_khoa():
    nk_id = request.form.get("id", type=int)
    ten = request.form.get("ten_nien_khoa", "").strip()
    nam_bd = request.form.get("nam_bat_dau", type=int)
    nam_kt = request.form.get("nam_ket_thuc", type=int)

    if not ten:
        flash("Vui lòng nhập tên niên khóa!", "danger")
        return redirect(url_for("admin.quan_li_du_lieu"))

    try:
        if nk_id:
            nk = NienKhoa.query.get(nk_id)
            if nk:
                nk.ten_nien_khoa = ten
                nk.nam_bat_dau = nam_bd
                nk.nam_ket_thuc = nam_kt
                flash("Đã cập nhật niên khóa.", "success")
        else:
            nk = NienKhoa(ten_nien_khoa=ten, nam_bat_dau=nam_bd, nam_ket_thuc=nam_kt)
            db.session.add(nk)
            flash("Đã thêm niên khóa mới.", "success")
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash("Tên niên khóa bị trùng hoặc dữ liệu không hợp lệ!", "danger")

    return redirect(url_for("admin.quan_li_du_lieu"))


@admin_bp.route("/nien-khoa/xoa/<int:nk_id>", methods=["POST"])
@admin_required
def xoa_nien_khoa(nk_id):
    nk = NienKhoa.query.get(nk_id)
    if nk:
        try:
            db.session.delete(nk)
            db.session.commit()
            flash("Đã xóa niên khóa.", "success")
        except Exception:
            db.session.rollback()
            flash("Không thể xóa niên khóa đang có dữ liệu lớp học.", "danger")
    return redirect(url_for("admin.quan_li_du_lieu"))



@admin_bp.route("/lop/luu", methods=["POST"])
@admin_required
def luu_lop():
    relation_id = request.form.get("id", type=int)
    ten_lop = request.form.get("ten_lop", "").strip()
    nien_khoa_id = request.form.get("nien_khoa_id", type=int)
    nk = NienKhoa.query.get(nien_khoa_id) if nien_khoa_id else None

    if not ten_lop or not nk:
        flash("Vui lòng nhập tên lớp và chọn niên khóa!", "danger")
        return redirect(url_for("admin.quan_li_du_lieu"))

    try:
        relation = LopNienKhoa.query.get(relation_id) if relation_id else None
        if relation_id and not relation:
            raise ValueError("Không tìm thấy lớp trong niên khóa cần sửa.")

        lop = relation.lop if relation else LopHoc.query.filter(
            func.lower(func.trim(LopHoc.ten_lop)) == ten_lop.lower()
        ).first()
        if lop and lop.ten_lop.strip().lower() != ten_lop.lower() and not relation:
            raise ValueError("Tên lớp đã tồn tại với cách viết khác.")
        if lop is None:
            rule = _get_or_create_rule()
            lop = LopHoc(ten_lop=ten_lop, si_so_toi_da=rule.si_so_toi_da)
            db.session.add(lop)
            db.session.flush()
        elif relation:
            duplicate_name = LopHoc.query.filter(
                func.lower(func.trim(LopHoc.ten_lop)) == ten_lop.lower(),
                LopHoc.id != lop.id
            ).first()
            if duplicate_name:
                raise ValueError("Tên lớp này đã được sử dụng. Vui lòng chọn tên khác.")
            lop.ten_lop = ten_lop

        existing_relation = LopNienKhoa.query.filter_by(
            lop_id=lop.id, nien_khoa_id=nien_khoa_id
        ).first()
        if relation:
            if existing_relation and existing_relation.id != relation.id:
                raise ValueError("Lớp đã được gắn với niên khóa này.")
            old_nk_id = relation.nien_khoa_id
            if old_nk_id != nien_khoa_id:
                has_members = NamHoccuaTre.query.filter_by(
                    lop_id=lop.id, nien_khoa_id=old_nk_id
                ).first()
                if has_members:
                    raise ValueError("Lớp đã có dữ liệu trẻ trong niên khóa hiện tại. Hãy thêm lớp vào niên khóa mới thay vì chuyển niên khóa của dữ liệu cũ.")
                relation.nien_khoa_id = nien_khoa_id
        elif not existing_relation:
            db.session.add(LopNienKhoa(lop_id=lop.id, nien_khoa_id=nien_khoa_id))
        else:
            raise ValueError("Lớp đã được gắn với niên khóa này.")

        db.session.commit()
        flash("Đã lưu lớp và niên khóa.", "success")
    except Exception as ex:
        db.session.rollback()
        flash(f"Không thể lưu lớp: {str(ex)}", "danger")
    return redirect(url_for("admin.quan_li_du_lieu"))


@admin_bp.route("/lop/xoa/<int:lop_id>", methods=["POST"])
@admin_required
def xoa_lop(lop_id):
    relation = LopNienKhoa.query.get(lop_id)
    if relation:
        try:
            has_members = NamHoccuaTre.query.filter_by(
                lop_id=relation.lop_id, nien_khoa_id=relation.nien_khoa_id
            ).first()
            if has_members:
                flash("Không thể gỡ lớp khỏi niên khóa đang có hồ sơ trẻ.", "danger")
            else:
                db.session.delete(relation)
                db.session.commit()
                flash("Đã gỡ lớp khỏi niên khóa.", "success")
        except Exception:
            db.session.rollback()
            flash("Không thể gỡ lớp khỏi niên khóa này.", "danger")
    return redirect(url_for("admin.quan_li_du_lieu"))


def register_admin_module(app):
    if admin_bp.name not in app.blueprints:
        app.register_blueprint(admin_bp)
