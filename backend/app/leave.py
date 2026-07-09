from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, LeaveRequest, MentorStudentMap
from app.auth import get_current_user, get_current_student, get_current_mentor, verify_csrf
from app.email_utils import send_leave_request_email, send_leave_status_email
from pydantic import BaseModel
import datetime

router = APIRouter(tags=["leave"])

class LeaveApplyData(BaseModel):
    start_date: datetime.date
    end_date: datetime.date
    reason: str

class LeaveStatusUpdate(BaseModel):
    status: str

@router.post("/apply", dependencies=[Depends(verify_csrf)])
def apply_leave(data: LeaveApplyData, current_user: User = Depends(get_current_student), db: Session = Depends(get_db)):
    if data.start_date > data.end_date:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Start date cannot be after end date")

    leave = LeaveRequest(
        student_id=current_user.student_profile.id,
        start_date=data.start_date,
        end_date=data.end_date,
        reason=data.reason,
        status="Pending"
    )
    db.add(leave)
    db.commit()
    db.refresh(leave)

    mapping = db.query(MentorStudentMap).filter(MentorStudentMap.student_id == current_user.student_profile.id).first()
    if mapping and mapping.mentor:
        send_leave_request_email(
            mentor_email=mapping.mentor.user.email,
            mentor_name=mapping.mentor.user.name,
            student_name=current_user.name,
            start_date=data.start_date.strftime("%Y-%m-%d"),
            end_date=data.end_date.strftime("%Y-%m-%d"),
            reason=data.reason
        )

    return {"message": "Leave request submitted", "leave_id": leave.id}

@router.put("/{leave_id}/status", dependencies=[Depends(verify_csrf)])
def update_leave_status(leave_id: int, data: LeaveStatusUpdate, current_user: User = Depends(get_current_mentor), db: Session = Depends(get_db)):
    if data.status not in ["Approved", "Rejected"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Status must be Approved or Rejected")

    leave = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")

    # Mentor can only approve their own mapped student's leaves
    mapping = db.query(MentorStudentMap).filter(
        MentorStudentMap.mentor_id == current_user.mentor_profile.id,
        MentorStudentMap.student_id == leave.student_id
    ).first()

    if not mapping:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not assigned to this student")

    leave.status = data.status
    db.commit()

    student_user = leave.student.user
    send_leave_status_email(
        student_email=student_user.email,
        student_name=student_user.name,
        status=data.status,
        start_date=leave.start_date.strftime("%Y-%m-%d"),
        end_date=leave.end_date.strftime("%Y-%m-%d")
    )

    return {"message": f"Leave {data.status}"}

@router.get("/student/{student_user_id}")
def get_student_leaves(student_user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    student = db.query(User).filter(User.id == student_user_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    # Access control
    if current_user.role == "student" and current_user.id != student_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot view other students leaves")
    elif current_user.role == "mentor":
        mapping = db.query(MentorStudentMap).filter(
            MentorStudentMap.mentor_id == current_user.mentor_profile.id,
            MentorStudentMap.student_id == student.student_profile.id
        ).first()
        if not mapping:
             raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not assigned to this student")

    leaves = db.query(LeaveRequest).filter(
        LeaveRequest.student_id == student.student_profile.id
    ).order_by(LeaveRequest.start_date.desc()).all()

    return [
        {
            "id": l.id,
            "start_date": l.start_date,
            "end_date": l.end_date,
            "reason": l.reason,
            "status": l.status
        }
        for l in leaves
    ]
