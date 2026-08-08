"""
Public Transparency Dashboard endpoints — deliberately unauthenticated.
Exposes only redacted, non-sensitive fields (no citizen identity, no raw
photo paths beyond what's already shown on the complaint itself) so any
citizen can see complaint status, deadlines, and officer accountability
without logging in — this is what makes escalation genuinely public.
"""
from datetime import datetime
from flask import Blueprint, jsonify, request
from sqlalchemy import func

from models import db, Complaint, User

public_bp = Blueprint("public", __name__, url_prefix="/api/public")

ACTIVE_STATUSES = ["reported", "verified", "assigned", "accepted", "work_started", "work_verified"]


def _redact(c: Complaint):
    now = datetime.utcnow()
    return {
        "id": c.id,
        "title": c.title,
        "issue_type": c.issue_type,
        "department": c.department,
        "severity": c.severity,
        "priority": c.priority,
        "status": c.status,
        "ward": c.ward,
        "support_count": c.support_count,
        "deadline": c.deadline.isoformat() if c.deadline else None,
        "overdue": bool(c.deadline and c.deadline < now and c.status not in ("closed",)),
        "current_escalation_level": c.current_escalation_level,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "resolved_at": c.resolved_at.isoformat() if c.resolved_at else None,
    }


@public_bp.route("/complaints", methods=["GET"])
def public_complaints():
    """Smart Public Pressure System: overdue/escalated complaints surface
    here automatically — no login required to see them."""
    query = Complaint.query.filter(Complaint.merged_into_id.is_(None))

    ward = request.args.get("ward")
    department = request.args.get("department")
    overdue_only = request.args.get("overdue")
    if ward:
        query = query.filter_by(ward=ward)
    if department:
        query = query.filter_by(department=department)
    if overdue_only == "true":
        query = query.filter(Complaint.deadline < datetime.utcnow(), Complaint.status.in_(ACTIVE_STATUSES))

    complaints = query.order_by(Complaint.created_at.desc()).limit(200).all()
    return jsonify([_redact(c) for c in complaints]), 200


@public_bp.route("/stats", methods=["GET"])
def public_stats():
    now = datetime.utcnow()

    total = Complaint.query.filter(Complaint.merged_into_id.is_(None)).count()
    resolved = Complaint.query.filter_by(status="closed").count()
    pending = Complaint.query.filter(Complaint.status.in_(ACTIVE_STATUSES)).count()
    overdue = Complaint.query.filter(
        Complaint.status.in_(ACTIVE_STATUSES), Complaint.deadline < now
    ).count()
    escalated_to_top = Complaint.query.filter(Complaint.current_escalation_level >= 4).count()

    by_category = (
        db.session.query(Complaint.issue_type, func.count(Complaint.id))
        .filter(Complaint.merged_into_id.is_(None))
        .group_by(Complaint.issue_type)
        .all()
    )
    by_ward = (
        db.session.query(Complaint.ward, func.count(Complaint.id))
        .filter(Complaint.merged_into_id.is_(None))
        .group_by(Complaint.ward)
        .order_by(func.count(Complaint.id).desc())
        .limit(10)
        .all()
    )

    return jsonify({
        "total_complaints": total,
        "resolved": resolved,
        "pending": pending,
        "overdue": overdue,
        "escalated_to_state_or_public": escalated_to_top,
        "by_category": [{"issue_type": t or "general", "count": c} for t, c in by_category],
        "by_ward": [{"ward": w or "unassigned", "count": c} for w, c in by_ward],
    }), 200


@public_bp.route("/officer-leaderboard", methods=["GET"])
def public_officer_leaderboard():
    """Redacted accountability view: names + scores only, for public trust,
    without exposing officer contact info or exact locations."""
    officers = User.query.filter_by(role="field_officer").order_by(User.accountability_score.desc()).all()
    return jsonify([
        {
            "name": o.name,
            "department": o.department,
            "ward": o.ward,
            "accountability_score": o.accountability_score,
        }
        for o in officers
    ]), 200
