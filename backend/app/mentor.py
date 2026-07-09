from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MentorStudentMap, MentorProfile, StudentProfile, User, LeaveRequest, ParentProfile
from app.auth import get_current_mentor, get_current_user

router = APIRouter(tags=["mentor"])

@router.get("/my-students")
def my_students(db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    if not current_user.mentor_profile:
        raise HTTPException(status_code=400, detail="Mentor profile not found. Contact admin.")
    mappings = db.query(MentorStudentMap).filter(MentorStudentMap.mentor_id == current_user.mentor_profile.id).all()
    data = []
    for m in mappings:
        data.append({
            "user_id": m.student.user.id,
            "profile_id": m.student.id,
            "name": m.student.user.name,
            "email": m.student.user.email,
            "roll": m.student.roll_no,
            "branch": m.student.branch,
            "year": m.student.year,
            "section": m.student.section
        })
    return data

@router.get("/my-parents")
def my_parents(db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    if not current_user.mentor_profile:
        raise HTTPException(status_code=400, detail="Mentor profile not found. Contact admin.")
    mappings = db.query(MentorStudentMap).filter(MentorStudentMap.mentor_id == current_user.mentor_profile.id).all()
    student_ids = [m.student_id for m in mappings]
    parents = db.query(ParentProfile).filter(ParentProfile.student_id.in_(student_ids)).all()
    
    data = []
    for p in parents:
        data.append({
            "user_id": p.user.id,
            "name": p.user.name,
            "student_roll": p.student.roll_no,
            "student_name": p.student.user.name
        })
    return data

@router.get("/leaves")
def mentor_leaves(db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    """Get all leave requests from students assigned to this mentor."""
    if not current_user.mentor_profile:
        raise HTTPException(status_code=400, detail="Mentor profile not found. Contact admin.")
    mappings = db.query(MentorStudentMap).filter(MentorStudentMap.mentor_id == current_user.mentor_profile.id).all()
    student_profile_ids = [m.student_id for m in mappings]
    if not student_profile_ids:
        return []
    leaves = db.query(LeaveRequest).filter(LeaveRequest.student_id.in_(student_profile_ids)).order_by(LeaveRequest.start_date.desc()).all()
    result = []
    for l in leaves:
        student = db.query(StudentProfile).filter(StudentProfile.id == l.student_id).first()
        result.append({
            "id": l.id,
            "student_name": student.user.name if student else "Unknown",
            "student_roll": student.roll_no if student else "",
            "start_date": str(l.start_date),
            "end_date": str(l.end_date),
            "reason": l.reason,
            "status": l.status
        })
    return result

@router.get("/students/{mentor_id}")
def mentor_students(mentor_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    mappings = db.query(MentorStudentMap).filter(MentorStudentMap.mentor_id == mentor_id).all()
    data = []
    for m in mappings:
        data.append({
            "name": m.student.user.name,
            "roll": m.student.roll_no,
            "section": m.student.section
        })
    return data
