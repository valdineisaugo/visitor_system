from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='operator')  # admin, operator
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    movements = db.relationship('Movement', backref='registered_by_user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == 'admin'


class Building(db.Model):
    __tablename__ = 'buildings'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(250))
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    movements = db.relationship('Movement', backref='building', lazy=True)


class Visitor(db.Model):
    __tablename__ = 'visitors'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    document = db.Column(db.String(30), nullable=False)
    document_type = db.Column(db.String(20), default='CPF')  # CPF, RG, CNH, Passaporte
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    company = db.Column(db.String(120))
    photo_path = db.Column(db.String(250))
    created_at = db.Column(db.DateTime, default=datetime.now)

    movements = db.relationship('Movement', backref='visitor', lazy=True)

    @property
    def has_photo(self):
        return self.photo_path is not None

    @property
    def total_visits(self):
        return len(self.movements)

    @property
    def last_visit(self):
        if self.movements:
            return max(self.movements, key=lambda m: m.entry_time)
        return None


class Movement(db.Model):
    __tablename__ = 'movements'

    id = db.Column(db.Integer, primary_key=True)
    visitor_id = db.Column(db.Integer, db.ForeignKey('visitors.id'), nullable=False)
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False)
    host_name = db.Column(db.String(120), nullable=False)
    floor = db.Column(db.String(20))
    purpose = db.Column(db.String(250))
    badge_number = db.Column(db.String(20))
    entry_time = db.Column(db.DateTime, default=datetime.now)
    exit_time = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    registered_by = db.Column(db.Integer, db.ForeignKey('users.id'))

    @property
    def is_active(self):
        return self.exit_time is None

    @property
    def duration(self):
        if not self.entry_time:
            return None
        end = self.exit_time or datetime.now()
        delta = end - self.entry_time
        total_seconds = int(delta.total_seconds())
        if total_seconds < 0:
            return '00h 00min'
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f'{hours:02d}h {minutes:02d}min'

    def to_dict(self):
        return {
            'id': self.id,
            'visitor': {
                'id': self.visitor.id,
                'name': self.visitor.name,
                'document': self.visitor.document,
                'document_type': self.visitor.document_type,
                'company': self.visitor.company or '',
                'photo_url': f'/static/uploads/photos/{self.visitor.photo_path}' if self.visitor.photo_path else None
            },
            'building': {
                'id': self.building.id,
                'name': self.building.name
            },
            'host_name': self.host_name,
            'floor': self.floor or '',
            'purpose': self.purpose or '',
            'badge_number': self.badge_number or '',
            'entry_time': self.entry_time.strftime('%d/%m/%Y %H:%M') if self.entry_time else None,
            'entry_time_iso': self.entry_time.isoformat() if self.entry_time else None,
            'exit_time': self.exit_time.strftime('%d/%m/%Y %H:%M') if self.exit_time else None,
            'exit_time_iso': self.exit_time.isoformat() if self.exit_time else None,
            'duration': self.duration,
            'is_active': self.is_active,
            'notes': self.notes or ''
        }


class Setting(db.Model):
    __tablename__ = 'settings'

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), unique=True, nullable=False)
    value = db.Column(db.String(250))

    @classmethod
    def get(cls, key, default=None):
        s = cls.query.filter_by(key=key).first()
        return s.value if s else default

    @classmethod
    def set_value(cls, key, value):
        s = cls.query.filter_by(key=key).first()
        if s:
            s.value = str(value)
        else:
            s = cls(key=key, value=str(value))
            db.session.add(s)
        db.session.commit()
