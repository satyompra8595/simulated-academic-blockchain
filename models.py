from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from datetime import datetime, timezone
import hashlib
from extensions import db  # Import db from extensions.py


# Initialize SQLAlchemy models
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)  # enrollment_no
    password_hash = db.Column(db.String(200), nullable=False)  # hashed dob
    role = db.Column(db.String(20), nullable=False)  # 'student'/'admin'/'verifier'

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class AuditEvent(db.Model):
    __tablename__ = 'audit_events'
    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(40), nullable=False, index=True)
    actor_username = db.Column(db.String(100), nullable=False)
    actor_role = db.Column(db.String(20), nullable=False)
    target = db.Column(db.String(100))
    details = db.Column(db.String(250))
    success = db.Column(db.Boolean)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
class StudentRecord(db.Model):
    __tablename__ = 'student_records'
    id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(100), nullable=False)
    father_name = db.Column(db.String(100), nullable=False)
    mother_name = db.Column(db.String(100), nullable=False)
    enrollment_no = db.Column(db.String(50), unique=True, nullable=False)
    ug_roll_no = db.Column(db.String(50))  # Ensure this column exists
    mobile_no = db.Column(db.String(10), nullable=False)
    email = db.Column(db.String(100))
    address = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(50), nullable=False)
    state = db.Column(db.String(50), nullable=False)
    pincode = db.Column(db.String(6), nullable=False)
    dob = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    subcategory = db.Column(db.String(20), nullable=False)
    nationality = db.Column(db.String(50), nullable=False)
    course = db.Column(db.String(100), nullable=False)
    fee_receipt_no = db.Column(db.String(50))
    fee_amount = db.Column(db.Numeric(10, 2))
    hostel = db.Column(db.Boolean, default=False)
    verified = db.Column(db.Boolean, default=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    def __init__(self, **kwargs):
        # Convert string dob to date object if needed
        if 'dob' in kwargs and isinstance(kwargs['dob'], str):
            kwargs['dob'] = datetime.strptime(kwargs['dob'], '%Y-%m-%d').date()
        super().__init__(**kwargs)



class Block(db.Model):
    __tablename__ = 'blocks'
    id = db.Column(db.Integer, primary_key=True)
    index = db.Column(db.Integer, nullable=False)
    previous_hash = db.Column(db.String(64))
    timestamp = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    transaction_type = db.Column(db.String(50))
    data = db.Column(db.Text)
    created_by = db.Column(db.String(100))
    hash = db.Column(db.String(64))  # <-- Add this line

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.hash = self.calculate_hash()  # <-- Add this line

    def calculate_hash(self):
        import hashlib
        hash_string = f"{self.index}{self.previous_hash}{self.timestamp}{self.transaction_type}{self.data}{self.created_by}"
        return hashlib.sha256(hash_string.encode()).hexdigest()