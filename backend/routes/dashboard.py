from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from models import db, Complaint, User, WorkOrder, EscalationLog

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.route("/command-center", methods=["GET"])
@jwt_required()
def command_center():
    """AI Command Center: single snapshot of everything happening right now."""
    now = datetime.utcnow()

    active_statuses = ["reported", "verified", "assigned", "accepted", "work_started", "work_verified"]

    teams_working = Complaint.query.filter(
        Complaint.status.in_(["assigned", "accepted", "work_started"])
    ).count()

    active_complaints = Complaint.query.filter(Complaint.status.in_(active_statuses)).count()

    pending_approvals = WorkOrder.query.filter_by(
        requires_budget_approval=True, budget_approved=False
    ).count()

    overdue = Complaint.query.filter(
        Complaint.status.in_(active_statuses), Complaint.deadline < now
    ).count()

    high_risk_wards = (
        db.session.query(Complaint.ward, func.count(Complaint.id).label("count"))
        .filter(Complaint.status.in_(active_statuses))
        .group_by(Complaint.ward)
        .order_by(func.count(Complaint.id).desc())
        .limit(5)
        .all()
    )

    resolved_today = Complaint.query.filter(
        Complaint.resolved_at >= now - timedelta(days=1)
    ).count()

    return jsonify({
        "teams_working": teams_working,
        "active_complaints": active_complaints,
        "pending_budget_approvals": pending_approvals,
        "overdue_complaints": overdue,
        "high_risk_wards": [{"ward": w or "unassigned", "open_complaints": c} for w, c in high_risk_wards],
        "resolved_last_24h": resolved_today,
    }), 200


@dashboard_bp.route("/accountability", methods=["GET"])
@jwt_required()
def accountability_scores():
    """AI Accountability Score per officer, recalculated on read for simplicity.
    In production this would run as a scheduled batch job."""
    officers = User.query.filter_by(role="field_officer").all()
    results = []

    for officer in officers:
        complaints = Complaint.query.filter_by(assigned_officer_id=officer.id).all()
        total = len(complaints)
        if total == 0:
            results.append({**officer.to_dict(), "computed_score": officer.accountability_score})
            continue

        closed = [c for c in complaints if c.status == "closed"]
        pending = [c for c in complaints if c.status != "closed"]
        missed_deadline = [c for c in complaints if c.deadline and c.deadline < datetime.utcnow() and c.status != "closed"]
        reopened = [c for c in complaints if c.current_escalation_level and c.status != "closed"]

        avg_resolution_hours = None
        if closed:
            total_hours = sum(
                (c.resolved_at - c.created_at).total_seconds() / 3600
                for c in closed if c.resolved_at
            )
            avg_resolution_hours = round(total_hours / len(closed), 1)

        score = 100.0
        score -= len(pending) * 2
        score -= len(missed_deadline) * 8
        score -= len(reopened) * 5
        score = max(0, min(100, score))

        officer.accountability_score = score
        results.append({
            **officer.to_dict(),
            "computed_score": round(score, 1),
            "total_complaints": total,
            "closed": len(closed),
            "pending": len(pending),
            "missed_deadlines": len(missed_deadline),
            "avg_resolution_hours": avg_resolution_hours,
        })

    db.session.commit()
    results.sort(key=lambda r: r["computed_score"], reverse=True)
    return jsonify(results), 200


@dashboard_bp.route("/corruption-flags", methods=["GET"])
@jwt_required()
def corruption_flags():
    """AI Corruption Detection: surfaces suspicious patterns for review.
    Simple heuristics here — swap in a real anomaly-detection model later."""
    flags = []

    # Complaints reopened multiple times at the same location
    reopened = Complaint.query.filter(Complaint.current_escalation_level >= 2).all()
    location_repeats = {}
    for c in reopened:
        key = (round(c.latitude or 0, 3), round(c.longitude or 0, 3), c.issue_type)
        location_repeats.setdefault(key, []).append(c.id)

    for key, ids in location_repeats.items():
        if len(ids) >= 2:
            flags.append({
                "type": "repeated_repair_same_location",
                "issue_type": key[2],
                "complaint_ids": ids,
                "note": "Same issue reopened/escalated multiple times at one location.",
            })

    # Officers with unusually long average resolution time
    officers = User.query.filter_by(role="field_officer").all()
    for officer in officers:
        closed = Complaint.query.filter_by(assigned_officer_id=officer.id, status="closed").all()
        if len(closed) >= 3:
            avg_hours = sum(
                (c.resolved_at - c.created_at).total_seconds() / 3600 for c in closed if c.resolved_at
            ) / len(closed)
            if avg_hours > 120:  # slower than 5 days on average
                flags.append({
                    "type": "unusually_long_delays",
                    "officer_id": officer.id,
                    "officer_name": officer.name,
                    "avg_resolution_hours": round(avg_hours, 1),
                })

    return jsonify(flags), 200


@dashboard_bp.route("/ask", methods=["POST"])
@jwt_required()
def decision_assistant():
    """AI Government Decision Assistant — a small set of canned analytical
    queries. Swap the keyword router for an LLM call (see anthropic_api_in_artifacts
    pattern) once you want free-form natural language questions answered."""
    data = request.get_json(force=True)
    question = (data.get("question") or "").lower()
    active_statuses = ["reported", "verified", "assigned", "accepted", "work_started", "work_verified"]

    if "urgent" in question or "ward" in question:
        rows = (
            db.session.query(Complaint.ward, func.count(Complaint.id))
            .filter(Complaint.status.in_(active_statuses))
            .group_by(Complaint.ward)
            .order_by(func.count(Complaint.id).desc())
            .limit(3)
            .all()
        )
        answer = [{"ward": w or "unassigned", "open_complaints": c} for w, c in rows]
        return jsonify({"question": question, "answer_type": "wards_needing_attention", "answer": answer}), 200

    if "overdue" in question or "officer" in question:
        rows = (
            db.session.query(User.id, User.name, func.count(Complaint.id))
            .join(Complaint, Complaint.assigned_officer_id == User.id)
            .filter(Complaint.deadline < datetime.utcnow(), Complaint.status.in_(active_statuses))
            .group_by(User.id)
            .order_by(func.count(Complaint.id).desc())
            .limit(5)
            .all()
        )
        answer = [{"officer_id": i, "officer_name": n, "overdue_complaints": c} for i, n, c in rows]
        return jsonify({"question": question, "answer_type": "officers_with_overdue", "answer": answer}), 200

    if "budget" in question or "cost" in question:
        total = db.session.query(func.sum(WorkOrder.estimated_cost)).filter(
            WorkOrder.status != "completed"
        ).scalar() or 0
        return jsonify({"question": question, "answer_type": "budget_required", "answer": {"estimated_total_cost": total}}), 200

    return jsonify({
        "question": question,
        "answer_type": "unrecognized",
        "answer": "Try asking about 'urgent wards', 'overdue officers', or 'budget required'.",
    }), 200
