from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Remark, MentorStudentMap
from app.auth import get_current_user, get_current_mentor, verify_csrf
from pydantic import BaseModel
import datetime

router = APIRouter(tags=["Remark"])

class RemarkAddData(BaseModel):
    student_user_id: int
    type: str
    priority: str
    remark_text: str

@router.post("/add", dependencies=[Depends(verify_csrf)])
def add_remark(data: RemarkAddData, db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    student = db.query(User).filter(User.id == data.student_user_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    mapping = db.query(MentorStudentMap).filter(
        MentorStudentMap.mentor_id == current_user.mentor_profile.id,
        MentorStudentMap.student_id == student.student_profile.id
    ).first()

    if not mapping:
        raise HTTPException(status_code=403, detail="Not assigned to this student")

    remark = Remark(
        student_id=student.student_profile.id,
        mentor_id=current_user.mentor_profile.id,
        type=data.type,
        priority=data.priority,
        remark_text=data.remark_text,
        date=datetime.date.today()
    )
    db.add(remark)
    db.commit()
    db.refresh(remark)
    return {"message": "Remark added successfully", "remark_id": remark.id}

@router.get("/student/{student_user_id}")
def get_remarks(student_user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    student = db.query(User).filter(User.id == student_user_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    if current_user.role == "student" and current_user.id != student_user_id:
        raise HTTPException(status_code=403, detail="Cannot view other students remarks")
    elif current_user.role == "mentor":
        mapping = db.query(MentorStudentMap).filter(
            MentorStudentMap.mentor_id == current_user.mentor_profile.id,
            MentorStudentMap.student_id == student.student_profile.id
        ).first()
        if not mapping:
             raise HTTPException(status_code=403, detail="Not assigned to this student")

    remarks = db.query(Remark).filter(Remark.student_id == student.student_profile.id).order_by(Remark.date.desc()).all()
    return [{
        "id": r.id,
        "mentor_name": r.mentor.user.name,
        "type": r.type,
        "priority": r.priority,
        "remark_text": r.remark_text,
        "date": r.date
    } for r in remarks]

@router.get("/mentor")
def mentor_all_remarks(db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    remarks = db.query(Remark).filter(Remark.mentor_id == current_user.mentor_profile.id).order_by(Remark.date.desc()).all()
    return [{
        "id": r.id,
        "student_user_id": r.student.user.id,
        "student_name": r.student.user.name,
        "student_roll": r.student.roll_no,
        "section": r.student.section,
        "type": r.type,
        "priority": r.priority,
        "remark_text": r.remark_text,
        "date": r.date
    } for r in remarks]

@router.delete("/{remark_id}", dependencies=[Depends(verify_csrf)])
def delete_remark(remark_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    remark = db.query(Remark).filter(Remark.id == remark_id).first()
    if not remark:
        raise HTTPException(status_code=404, detail="Remark not found")
    if remark.mentor_id != current_user.mentor_profile.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this remark")

    db.delete(remark)
    db.commit()
    return {"message": "Remark deleted successfully"}
