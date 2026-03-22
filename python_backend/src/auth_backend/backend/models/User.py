from flask_login import UserMixin
from .. import db


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id       = db.Column(db.Integer, primary_key=True)
    email    = db.Column(db.String(150), unique=True, nullable=False)
    name     = db.Column(db.String(100), nullable=False)
    password = db.Column(db.String(256), nullable=False)

    def to_dict(self):
        return {
            'id':    self.id,
            'name':  self.name,
            'email': self.email,
        }