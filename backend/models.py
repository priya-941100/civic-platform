from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    """Citizens, officers, and admins all live here, differentiated by role."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(255), nullable=False)

    # citizen | field_officer | municipal_commissioner | district_collector | state_government | admin
    role = db.Column(db.String(40), nullable=False, default="citizen")
    department = db.Column(db.String(80))  # roads, sanitation, water, electricity, etc.
    ward = db.Column(db.String(80))

    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)

    is_available = db.Column(db.Boolean, default=True)  # for officers/field teams
    accountability_score = db.Column(db.Float, default=100.0)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "department": self.department,
            "ward": self.ward,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "is_available": self.is_available,
            "accountability_score": self.accountability_score,
        }


class Complaint(db.Model):
    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    citizen_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    photo_path = db.Column(db.String(255))

    # AI-derived fields
    issue_type = db.Column(db.String(80))       # pothole, garbage, streetlight, water_leak, ...
    department = db.Column(db.String(80))
    severity = db.Column(db.String(20))          # low | medium | high | critical
    estimated_time_hours = db.Column(db.Float)
    estimated_cost = db.Column(db.Float)
    required_workers = db.Column(db.Integer)

    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    address = db.Column(db.String(255))
    ward = db.Column(db.String(80))

    # reported -> verified -> assigned -> accepted -> work_started ->
    # work_verified -> citizen_confirmation -> closed  (or reopened)
    status = db.Column(db.String(30), default="reported")
    priority = db.Column(db.String(20), default="medium")

    support_count = db.Column(db.Integer, default=1)  # AI complaint voting / merging
    merged_into_id = db.Column(db.Integer, db.ForeignKey("complaints.id"), nullable=True)

    assigned_officer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    deadline = db.Column(db.DateTime)
    current_escalation_level = db.Column(db.Integer, default=0)

    after_photo_path = db.Column(db.String(255))
    ai_verification_result = db.Column(db.String(20))  # pending | approved | rejected

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)

    def to_dict(self):
        return {
            "id": self.id,
            "citizen_id": self.citizen_id,
            "title": self.title,
            "description": self.description,
            "photo_path": self.photo_path,
            "issue_type": self.issue_type,
            "department": self.department,
            "severity": self.severity,
            "estimated_time_hours": self.estimated_time_hours,
            "estimated_cost": self.estimated_cost,
            "required_workers": self.required_workers,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "address": self.address,
            "ward": self.ward,
            "status": self.status,
            "priority": self.priority,
            "support_count": self.support_count,
            "assigned_officer_id": self.assigned_officer_id,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "current_escalation_level": self.current_escalation_level,
            "ai_verification_result": self.ai_verification_result,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class WorkOrder(db.Model):
    __tablename__ = "work_orders"

    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey("complaints.id"), nullable=False)
    officer_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    materials_required = db.Column(db.String(255))
    estimated_cost = db.Column(db.Float)
    estimated_time_hours = db.Column(db.Float)
    requires_budget_approval = db.Column(db.Boolean, default=False)
    budget_approved = db.Column(db.Boolean, default=False)

    status = db.Column(db.String(30), default="created")  # created, in_progress, completed, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "complaint_id": self.complaint_id,
            "officer_id": self.officer_id,
            "materials_required": self.materials_required,
            "estimated_cost": self.estimated_cost,
            "estimated_time_hours": self.estimated_time_hours,
            "requires_budget_approval": self.requires_budget_approval,
            "budget_approved": self.budget_approved,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EscalationLog(db.Model):
    __tablename__ = "escalation_logs"

    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey("complaints.id"), nullable=False)
    level = db.Column(db.Integer, nullable=False)
    escalated_to_role = db.Column(db.String(40), nullable=False)
    reason = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "complaint_id": self.complaint_id,
            "level": self.level,
            "escalated_to_role": self.escalated_to_role,
            "reason": self.reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
