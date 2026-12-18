from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
import cloudinary
app = Flask(__name__)

app.secret_key = 'mam_xanh_secret_key'

# Cấu hình kết nối MySQL
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:root@localhost/nhatredb?charset=utf8mb4'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = True

# Khởi tạo SQLAlchemy
db = SQLAlchemy(app=app)

# Khởi tạo LoginManager
login = LoginManager(app=app)

login.login_view = 'login_view'
login.login_message = 'Vui lòng đăng nhập để sử dụng chức năng này.'
login.login_message_category = 'info'

cloudinary.config(
    cloud_name="istlvwek",
    api_key="837455581538777",
    api_secret="ZvleeImjDYDRBh1V6A_LicNRu6w"
)