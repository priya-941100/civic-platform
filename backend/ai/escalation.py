"""
AI Escalation Engine
----------------------
Every complaint gets a deadline ladder (see Config.ESCALATION_LADDER).
run_escalation_check() is meant to be called on a schedule (APScheduler,
cron, or a Celery beat task) and walks every open complaint, bumping it
to the next escalation level if it has blown past that level's deadline.
"""
from datetime import datetime, timedelta
from models import db, Complaint, EscalationLog, User

OPEN_STATUSES = ["reported", "verified", "assigned", "accepted", "work_started", "work_verified"]


def set_initial_deadline(complaint: Complaint, deadline_hours: float):
    complaint.deadline = datetime.utcnow() + timedelta(hours=deadline_hours)
    complaint.current_escalation_level = 0


def run_escalation_check(app):
    """Walk all open complaints and escalate any that are overdue for
    their current level. Call this from a scheduler tick."""
    with app.app_context():
        ladder = app.config["ESCALATION_LADDER"]
        now = datetime.utcnow()

        overdue = Complaint.query.filter(
            Complaint.status.in_(OPEN_STATUSES),
            Complaint.deadline.isnot(None),
            Complaint.deadline < now,
        ).all()

        escalated = []
        for complaint in overdue:
            next_level = complaint.current_escalation_level + 1
            if next_level > len(ladder):
                continue  # already at the top of the ladder (public dashboard)

            day_offset, role = ladder[next_level - 1]
            complaint.current_escalation_level = next_level
            # push the deadline out by the gap to the next ladder step so we
            # don't re-escalate every tick
            complaint.deadline = now + timedelta(days=1)
            complaint.priority = "critical" if next_level >= len(ladder) - 1 else complaint.priority

            log = EscalationLog(
                complaint_id=complaint.id,
                level=next_level,
                escalated_to_role=role,
                reason=f"No resolution within deadline for level {next_level - 1}",
            )
            db.session.add(log)
            escalated.append({"complaint_id": complaint.id, "escalated_to": role, "level": next_level})

        db.session.commit()
        return escalated


def merge_or_vote(new_complaint: Complaint, threshold_km=0.3):
    """AI Complaint Voting: if a very similar complaint already exists
    nearby with the same issue_type, bump its support_count instead of
    creating a duplicate. Returns the complaint that should be kept."""
    from geopy.distance import geodesic

    if not (new_complaint.latitude and new_complaint.longitude and new_complaint.issue_type):
        return new_complaint

    candidates = Complaint.query.filter(
        Complaint.issue_type == new_complaint.issue_type,
        Complaint.status.in_(OPEN_STATUSES),
        Complaint.id != new_complaint.id,
    ).all()

    for existing in candidates:
        if not (existing.latitude and existing.longitude):
            continue
        dist = geodesic(
            (new_complaint.latitude, new_complaint.longitude),
            (existing.latitude, existing.longitude),
        ).km
        if dist <= threshold_km:
            existing.support_count = (existing.support_count or 1) + 1
            if existing.support_count >= 50:
                existing.priority = "critical"
            elif existing.support_count >= 10:
                existing.priority = "high"
            new_complaint.merged_into_id = existing.id
            new_complaint.status = "closed"
            db.session.commit()
            return existing

    return new_complaint
