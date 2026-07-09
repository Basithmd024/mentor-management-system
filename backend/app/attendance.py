from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, AttendanceRecord, MentorStudentMap
from app.auth import get_current_user, get_current_mentor, verify_csrf
from pydantic import BaseModel
import datetime

router = APIRouter(tags=["attendance"])

class AttendanceCreate(BaseModel):
    student_user_id: int
    date: datetime.date
    status: str

@router.post("/mark", dependencies=[Depends(verify_csrf)])
def mark_attendance(data: AttendanceCreate, current_user: User = Depends(get_current_mentor), db: Session = Depends(get_db)):
    student = db.query(User).filter(User.id == data.student_user_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    # Check mapping
    mapping = db.query(MentorStudentMap).filter(
        MentorStudentMap.mentor_id == current_user.mentor_profile.id,
        MentorStudentMap.student_id == student.student_profile.id
    ).first()

    if not mapping:
         raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not assigned to this student")

    if data.status not in ["Present", "Absent"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Status must be Present or Absent")

    # Check if record already exists, update it if so
    record = db.query(AttendanceRecord).filter(
        AttendanceRecord.student_id == student.student_profile.id,
        AttendanceRecord.date == data.date
    ).first()

    if record:
        record.status = data.status
    else:
        record = AttendanceRecord(
            student_id=student.student_profile.id,
            date=data.date,
            status=data.status
        )
        db.add(record)
    
    db.commit()
    return {"message": "Attendance marked successfully"}

@router.get("/student/{student_user_id}")
def get_student_attendance(student_user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    student = db.query(User).filter(User.id == student_user_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    # Access control: only the student themself or their assigned mentor or an admin can view
    if current_user.role == "student" and current_user.id != student_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot view other students attendance")
    elif current_user.role == "mentor":
        mapping = db.query(MentorStudentMap).filter(
            MentorStudentMap.mentor_id == current_user.mentor_profile.id,
            MentorStudentMap.student_id == student.student_profile.id
        ).first()
        if not mapping:
             raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not assigned to this student")

    records = db.query(AttendanceRecord).filter(
        AttendanceRecord.student_id == student.student_profile.id
    ).order_by(AttendanceRecord.date.desc()).all()

    return [
        {
            "id": r.id,
            "date": r.date,
            "status": r.status
        }
        for r in records
    ]
