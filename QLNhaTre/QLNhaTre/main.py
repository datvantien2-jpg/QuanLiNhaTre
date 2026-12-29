from QLNhaTr_base import app, db

from QLNhaTr_base import index
from QLNhaTr_base import models


if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug=True)