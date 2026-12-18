from QLNhaTr_base.models import User, Tre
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

