from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Mark, Course, MentorStudentMap
from app.auth import get_current_user, get_current_mentor, verify_csrf
from pydantic import BaseModel

router = APIRouter(tags=["Mark"])

class MarkAddData(BaseModel):
    student_user_id: int
    course_id: int
    marks_obtained: int
    max_marks: int = 100

@router.post("/add", dependencies=[Depends(verify_csrf)])
def add_mark(data: MarkAddData, db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    student = db.query(User).filter(User.id == data.student_user_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    course = db.query(Course).filter(Course.id == data.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    mapping = db.query(MentorStudentMap).filter(
        MentorStudentMap.mentor_id == current_user.mentor_profile.id,
        MentorStudentMap.student_id == student.student_profile.id
    ).first()

    if not mapping:
        raise HTTPException(status_code=403, detail="Not assigned to this student")

    existing_mark = db.query(Mark).filter(
        Mark.student_id == student.student_profile.id,
        Mark.course_id == course.id
    ).first()

    if existing_mark:
        existing_mark.marks_obtained = data.marks_obtained
        existing_mark.max_marks = data.max_marks
    else:
        mark = Mark(
            student_id=student.student_profile.id,
            course_id=course.id,
            marks_obtained=data.marks_obtained,
            max_marks=data.max_marks
        )
        db.add(mark)
        
    db.commit()
    return {"message": "Marks added successfully"}

@router.get("/student/{student_user_id}")
def get_marks(student_user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    student = db.query(User).filter(User.id == student_user_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    if current_user.role == "student" and current_user.id != student_user_id:
        raise HTTPException(status_code=403, detail="Cannot view other students marks")
    elif current_user.role == "mentor":
        mapping = db.query(MentorStudentMap).filter(
            MentorStudentMap.mentor_id == current_user.mentor_profile.id,
            MentorStudentMap.student_id == student.student_profile.id
        ).first()
        if not mapping:
             raise HTTPException(status_code=403, detail="Not assigned to this student")

    marks = db.query(Mark).filter(Mark.student_id == student.student_profile.id).all()
    return [{
        "id": m.id,
        "course_name": m.course.name,
        "course_code": m.course.code,
        "marks_obtained": m.marks_obtained,
        "max_marks": m.max_marks
    } for m in marks]
