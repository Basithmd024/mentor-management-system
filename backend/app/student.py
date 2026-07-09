from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MentorStudentMap
from app.auth import get_current_student
from app.models import User

router = APIRouter(tags=["student"])

@router.get("/my-mentor")
def my_mentor(db: Session = Depends(get_db), current_user: User = Depends(get_current_student)):
    """Get the mentor assigned to the current student."""
    if not current_user.student_profile:
        return {"mentor_name": "Not Assigned", "department": "", "mentor_user_id": None}
    mapping = db.query(MentorStudentMap).filter(MentorStudentMap.student_id == current_user.student_profile.id).first()
    if not mapping:
        return {"mentor_name": "Not Assigned", "department": "", "mentor_user_id": None}
    return {
        "mentor_name": mapping.mentor.user.name,
        "department": mapping.mentor.department,
        "mentor_user_id": mapping.mentor.user.id
    }

@router.get("/my-profile")
def my_profile(current_user: User = Depends(get_current_student)):
    """Get the current student's profile details."""
    sp = current_user.student_profile
    return {
        "user_id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "roll_no": sp.roll_no if sp else "",
        "branch": sp.branch if sp else "",
        "year": sp.year if sp else "",
        "section": sp.section if sp else ""
    }

@router.get("/mentor/{student_id}")
def student_mentor(student_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_student)):
    mapping = db.query(MentorStudentMap).filter(MentorStudentMap.student_id == student_id).first()
    if not mapping:
        return {"mentor_name": "Not Assigned", "department": ""}
    return {
        "mentor_name": mapping.mentor.user.name,
        "department": mapping.mentor.department
    }
