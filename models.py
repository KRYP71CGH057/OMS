# models.py
from flask_sqlalchemy import SQLAlchemy

# Create a db instance without initializing it
db = SQLAlchemy()

class ValidWorkID(db.Model):
    __tablename__ = 'validworkid'
    workid = db.Column(db.String(10), primary_key=True)

class User(db.Model):
    __tablename__ = 'users'
    workid = db.Column(db.String(10), db.ForeignKey('validworkid.workid'), primary_key=True)
    first = db.Column(db.String(50))
    last = db.Column(db.String(50))
    password = db.Column(db.String(64))  # SHA-256 hash
    role = db.Column(db.String(10))

class File(db.Model):
    __tablename__ = 'files'
    fileid = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255))
    filedata = db.Column(db.LargeBinary)
    workid = db.Column(db.String(10), db.ForeignKey('users.workid'))