from QLNhaTr_base import app, db

# Import để đăng ký các route
from QLNhaTr_base import index

# Import các model để SQLAlchemy nhận diện
from QLNhaTr_base import models


if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug=True)