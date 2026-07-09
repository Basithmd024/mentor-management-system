"""Seed the database with initial users that have proper profiles."""
from app.database import SessionLocal, Base, engine
from app.models import User, MentorProfile, StudentProfile, MentorStudentMap
from app.auth import get_password_hash
import sys
import os

sys.path.insert(0, os.path.realpath(os.path.join(os.path.dirname(__file__), '..')))

def seed_users():
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # --- Admin ---
        if not db.query(User).filter(User.email == "admin@sys.com").first():
            admin = User(name="Admin", email="admin@sys.com", password=get_password_hash("admin123"), role="admin")
            db.add(admin)
            db.commit()
            db.refresh(admin)
            print(f"  Admin  → admin@sys.com / admin123")

        # --- Mentor ---
        if not db.query(User).filter(User.email == "mentor@sys.com").first():
            mentor_user = User(name="Dr. Mentor", email="mentor@sys.com", password=get_password_hash("mentor123"), role="mentor")
            db.add(mentor_user)
            db.commit()
            db.refresh(mentor_user)

            mentor_profile = MentorProfile(user_id=mentor_user.id, department="Computer Science")
            db.add(mentor_profile)
            db.commit()
            print(f"  Mentor → mentor@sys.com / mentor123")
        else:
            # Ensure profile exists for existing mentor user
            mentor_user = db.query(User).filter(User.email == "mentor@sys.com").first()
            if mentor_user and not mentor_user.mentor_profile:
                mentor_profile = MentorProfile(user_id=mentor_user.id, department="Computer Science")
                db.add(mentor_profile)
                db.commit()
                print(f"  Mentor profile created for existing mentor user")

        # --- Student ---
        if not db.query(User).filter(User.email == "student@sys.com").first():
            student_user = User(name="John Student", email="student@sys.com", password=get_password_hash("student123"), role="student")
            db.add(student_user)
            db.commit()
            db.refresh(student_user)

            student_profile = StudentProfile(
                user_id=student_user.id,
                roll_no="2026CS001",
                branch="CSE",
                year="3",
                section="CSE-A"
            )
            db.add(student_profile)
            db.commit()
            print(f"  Student → student@sys.com / student123")
        else:
            # Ensure profile exists for existing student user
            student_user = db.query(User).filter(User.email == "student@sys.com").first()
            if student_user and not student_user.student_profile:
                student_profile = StudentProfile(
                    user_id=student_user.id,
                    roll_no="2026CS001",
                    branch="CSE",
                    year="3",
                    section="CSE-A"
                )
                db.add(student_profile)
                db.commit()
                print(f"  Student profile created for existing student user")

        # --- Assign student to mentor ---
        mentor_user = db.query(User).filter(User.email == "mentor@sys.com").first()
        student_user = db.query(User).filter(User.email == "student@sys.com").first()
        if mentor_user and student_user and mentor_user.mentor_profile and student_user.student_profile:
            existing = db.query(MentorStudentMap).filter(
                MentorStudentMap.mentor_id == mentor_user.mentor_profile.id,
                MentorStudentMap.student_id == student_user.student_profile.id
            ).first()
            if not existing:
                mapping = MentorStudentMap(
                    mentor_id=mentor_user.mentor_profile.id,
                    student_id=student_user.student_profile.id
                )
                db.add(mapping)
                db.commit()
                print(f"  Mapped: John Student → Dr. Mentor")

        print("\n✅ Seed complete! All users have proper profiles.")
        print("\nLogin Credentials:")
        print("  Admin   → admin@sys.com    / admin123")
        print("  Mentor  → mentor@sys.com   / mentor123")
        print("  Student → student@sys.com  / student123")
    finally:
        db.close()

if __name__ == "__main__":
    seed_users()
