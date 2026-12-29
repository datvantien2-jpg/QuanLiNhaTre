
from QLNhaTr_base import app, db
from QLNhaTr_base import index, models  
from QLNhaTr_base.admin_module import register_admin_module

register_admin_module(app)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
