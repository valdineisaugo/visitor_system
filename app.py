import os
from flask import Flask
from flask_login import LoginManager
from config import Config
from models import db, User, Building, Setting


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)

    login_manager = LoginManager(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Faça login para acessar esta página.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from routes.auth import auth_bp
    from routes.main import main_bp
    from routes.visitors import visitors_bp
    from routes.movements import movements_bp
    from routes.reports import reports_bp
    from routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(visitors_bp, url_prefix='/visitors')
    app.register_blueprint(movements_bp, url_prefix='/movements')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    app.register_blueprint(api_bp, url_prefix='/api')

    @app.template_filter('fmt_dt')
    def fmt_dt(dt):
        return dt.strftime('%d/%m/%Y %H:%M') if dt else '—'

    @app.template_filter('fmt_date')
    def fmt_date(dt):
        return dt.strftime('%d/%m/%Y') if dt else '—'

    with app.app_context():
        db.create_all()
        _seed()

    return app


def _seed():
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', name='Administrador', role='admin', active=True)
        admin.set_password('admin123')
        db.session.add(admin)

    if not Building.query.first():
        db.session.add(Building(name='Sede Principal', address='Rua Principal, 100 — Centro'))

    if not Setting.query.filter_by(key='webcam_enabled').first():
        db.session.add(Setting(key='webcam_enabled', value='true'))

    db.session.commit()


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
