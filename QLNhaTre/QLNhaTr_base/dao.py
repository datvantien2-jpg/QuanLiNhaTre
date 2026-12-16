from QLNhaTr_base.models import User
from QLNhaTr_base import db

from werkzeug.security import generate_password_hash, check_password_hash

# Kiểm tra đăng nhập
def authenticate(username, password):
    user = User.query.filter(User.username.__eq__(username.strip())).first()

    if user and check_password_hash(user.password, password):
        return user

    return None

# Lấy người dùng theo ID
def get_user_by_id(user_id):
    return User.query.get(int(user_id))

# Thêm tài khoản
def add_user(full_name, username, password):
    password = generate_password_hash(password)
    user = User(
        full_name=full_name.strip(),
        username=username.strip(),
        password=password
    )

    db.session.add(user)
    db.session.commit()

    return user