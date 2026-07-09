from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, ParentProfile, StudentProfile, AttendanceRecord, Mark, Remark, Course, MentorStudentMap
from app.auth import get_current_parent

router = APIRouter(tags=["Parent"])

@router.get("/dashboard-data")
def get_parent_dashboard_data(
    current_user: User = Depends(get_current_parent),
    db: Session = Depends(get_db)
):
    parent = db.query(ParentProfile).filter(ParentProfile.user_id == current_user.id).first()
    if not parent:
        raise HTTPException(status_code=404, detail="Parent profile not found")

    student = db.query(StudentProfile).filter(StudentProfile.id == parent.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Assigned student not found")

    # Attendance
    attendance_records = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == student.id).order_by(AttendanceRecord.date.desc()).all()
    total_classes = len(attendance_records)
    present_classes = sum(1 for r in attendance_records if r.status == 'Present')
    attendance_percentage = (present_classes / total_classes * 100) if total_classes > 0 else 0

    attendance_data = [{
        "date": str(r.date),
        "status": r.status
    } for r in attendance_records]

    # Marks
    marks_records = db.query(Mark).filter(Mark.student_id == student.id).all()
    marks_data = []
    for m in marks_records:
        course = db.query(Course).filter(Course.id == m.course_id).first()
        marks_data.append({
            "course": course.name if course else "Unknown",
            "marks_obtained": m.marks_obtained,
            "max_marks": m.max_marks
        })

    # Remarks
    remarks_records = db.query(Remark).filter(Remark.student_id == student.id).order_by(Remark.date.desc()).all()
    remarks_data = [{
        "date": str(r.date),
        "type": r.type,
        "priority": r.priority,
        "text": r.remark_text,
        "mentor_name": r.mentor.user.name if r.mentor else "Unknown"
    } for r in remarks_records]

    # Assigned Mentor (for chat)
    mapping = db.query(MentorStudentMap).filter(MentorStudentMap.student_id == student.id).first()
    mentor_data = None
    if mapping and mapping.mentor:
        mentor_data = {
            "id": mapping.mentor.id,
            "user_id": mapping.mentor.user_id,
            "name": mapping.mentor.user.name,
            "department": mapping.mentor.department
        }

    return {
        "student": {
            "name": student.user.name,
            "roll_no": student.roll_no,
            "branch": student.branch,
            "year": student.year,
            "section": student.section
        },
        "attendance": {
            "percentage": round(attendance_percentage, 2),
            "total_classes": total_classes,
            "present_classes": present_classes,
            "history": attendance_data
        },
        "marks": marks_data,
        "remarks": remarks_data,
        "mentor": mentor_data
    }
