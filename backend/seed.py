"""Run with: python seed.py
Creates a citizen, a few field officers across departments, and one
sample complaint so the API/frontend has something to show immediately.
"""
from app import create_app
from models import db, User, Complaint
from ai.classifier import classify_text
from ai.escalation import set_initial_deadline

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    citizen = User(name="Devi Priya", email="citizen@example.com", role="citizen",
                    ward="Anna Nagar", latitude=13.0850, longitude=80.2101)
    citizen.set_password("password123")

    officer1 = User(name="Ravi Kumar", email="ravi.roads@example.com", role="field_officer",
                     department="roads", ward="Anna Nagar", latitude=13.0865, longitude=80.2110,
                     is_available=True, accountability_score=88)
    officer1.set_password("password123")

    officer2 = User(name="Meena S", email="meena.sanitation@example.com", role="field_officer",
                     department="sanitation", ward="Anna Nagar", latitude=13.0830, longitude=80.2080,
                     is_available=True, accountability_score=76)
    officer2.set_password("password123")

    admin = User(name="District Admin", email="admin@example.com", role="district_collector")
    admin.set_password("password123")

    db.session.add_all([citizen, officer1, officer2, admin])
    db.session.commit()

    ai_result = classify_text(
        "Large pothole near bus stand",
        "There is a dangerous pothole near the Anna Nagar bus stand causing accidents.",
    )
    complaint = Complaint(
        citizen_id=citizen.id,
        title="Large pothole near bus stand",
        description="There is a dangerous pothole near the Anna Nagar bus stand causing accidents.",
        issue_type=ai_result["issue_type"],
        department=ai_result["department"],
        severity=ai_result["severity"],
        priority=ai_result["priority"],
        required_workers=ai_result["required_workers"],
        estimated_time_hours=ai_result["estimated_time_hours"],
        estimated_cost=ai_result["estimated_cost"],
        latitude=13.0855, longitude=80.2105, ward="Anna Nagar",
        status="reported",
    )
    set_initial_deadline(complaint, ai_result["deadline_hours"])
    db.session.add(complaint)
    db.session.commit()

    print("Seed complete.")
    print("Citizen login:  citizen@example.com / password123")
    print("Officer login:  ravi.roads@example.com / password123")
    print("Admin login:    admin@example.com / password123")
