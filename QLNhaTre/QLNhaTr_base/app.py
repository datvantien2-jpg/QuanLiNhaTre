from functools import wraps
import os
import sqlite3
from pathlib import Path
import dao

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "nha_tre.db"

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
app.config["DATABASE"] = str(DATABASE)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            flash("Vui lòng đăng nhập để sử dụng chức năng này.", "info")
            return redirect(url_for("login", next=request.path))
        return view(**kwargs)
    return wrapped_view

# Các nhóm chức năng hiển thị trên trang chủ.
FEATURES = [
    {
        "title": "Quản lí trẻ", "description": "Thêm, tra cứu, cập nhật và quản lí hồ sơ trẻ.",
        "icon": "👧", "color": "blue",
        "endpoint": "feature", "slug": "quan-li-tre"
    },
    {
        "title": "Lập danh sách lớp", "description": "Sắp xếp trẻ vào lớp và theo dõi sĩ số.",
        "icon": "📚", "color": "orange",
        "endpoint": "feature", "slug": "danh-sach-lop"
    },
    {
        "title": "Quản lí học phí", "description": "Theo dõi học phí, tiền ăn và các khoản thu.",
        "icon": "💳", "color": "blue",
        "endpoint": "feature", "slug": "hoc-phi"
    },
    {
        "title": "Ghi nhận sức khỏe", "description": "Ghi nhận tình trạng sức khỏe hằng ngày của trẻ.",
        "icon": "🩺", "color": "orange",
        "endpoint": "feature", "slug": "suc-khoe"
    },
    {
        "title": "Thống kê, báo cáo", "description": "Tổng hợp sĩ số, giới tính và tình hình thu phí.",
        "icon": "📊", "color": "blue",
        "endpoint": "feature", "slug": "thong-ke"
    },
    {
        "title": "Thay đổi quy định", "description": "Cập nhật các quy định áp dụng trong nhà trẻ.",
        "icon": "⚙️", "color": "orange",
        "endpoint": "feature", "slug": "quy-dinh"
    },
]


@app.route("/")
def index():
    return render_template("index.html", features=FEATURES)


@app.route("/dang-ky", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not username or not password:
            flash("Vui lòng nhập đầy đủ thông tin.", "error")
        elif len(password) < 3:
            flash("Mật khẩu cần có ít nhất 3 ký tự.", "error")
        elif password != confirm_password:
            flash("Mật khẩu xác nhận không khớp.", "error")
        else:
            db = get_db()
            try:
                db.execute(
                    "INSERT INTO users (full_name, username, password_hash) VALUES (?, ?, ?)",
                    (full_name, username, generate_password_hash(password))
                )
                db.commit()
                flash("Đăng ký thành công. Bạn có thể đăng nhập.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Tên đăng nhập đã tồn tại. Vui lòng chọn tên khác.", "error")

    return render_template("register.html")


@app.route('/feature/<slug>')
@login_required
def feature(slug):
    selected = next(
        (item for item in FEATURES if item['slug'] == slug),
        None
    )
    if selected is None:
        return render_template('404.html'), 404

    # Khi bấm vào "Quản lí trẻ" sẽ chuyển sang trang quản lí trẻ
    if slug == 'quan-li-tre':
        return redirect(url_for('quan_li_tre'))

    return render_template('feature.html', feature=selected)

@app.route('/quan-li-tre')
@login_required
def quan_li_tre():
    kw = request.args.get('kw', '').strip()
    ds_tre = dao.get_all_tre(kw=kw)
    return render_template('quan_li_tre.html', ds_tre=ds_tre, kw=kw)

@app.route("/dang-nhap", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Tên đăng nhập hoặc mật khẩu không chính xác.", "error")
        else:
            session.clear()
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            flash(f"Xin chào {user['full_name']}!", "success")
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("index"))

    return render_template("login.html")

@app.route("/dang-xuat", methods=["POST"])
def logout():
    session.clear()
    flash("Bạn đã đăng xuất.", "success")
    return redirect(url_for("index"))

@app.route("/chuc-nang/<slug>")
@login_required
def feature(slug):
    selected = next((item for item in FEATURES if item["slug"] == slug), None)
    if selected is None:
        return render_template("404.html"), 404
    return render_template("feature.html", feature=selected)

@app.errorhandler(404)
def page_not_found(_error):
    return render_template("404.html"), 404

if __name__ == "__main__":
    app.run(debug=True)
