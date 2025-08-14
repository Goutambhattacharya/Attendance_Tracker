from flask_login import UserMixin
from app import db, login_manager
from sqlalchemy.orm import validates

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(50), default='employee')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)  # Present, Absent, Remote

    user = db.relationship('User', backref='attendances')

    @validates('timestamp')
    def set_date_from_timestamp(self, key, value):
        self.date = value.date() if value else None
        return value
