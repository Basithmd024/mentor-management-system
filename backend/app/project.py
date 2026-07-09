from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Project, MentorStudentMap
from app.auth import get_current_user, get_current_student, get_current_mentor, verify_csrf
from pydantic import BaseModel
import datetime

router = APIRouter(tags=["Project"])

class ProjectSubmitData(BaseModel):
    title: str
    file_url: str

class ProjectEvaluateData(BaseModel):
    marks: int
    feedback: str

@router.post("/submit", dependencies=[Depends(verify_csrf)])
def submit_project(data: ProjectSubmitData, db: Session = Depends(get_db), current_user: User = Depends(get_current_student)):
    project = Project(
        student_id=current_user.student_profile.id,
        title=data.title,
        file_url=data.file_url,
        status="Submitted",
        submitted_on=datetime.date.today()
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return {"message": "Project submitted successfully", "project_id": project.id}

@router.get("/student/{student_user_id}")
def get_student_projects(student_user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    student = db.query(User).filter(User.id == student_user_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    if current_user.role == "student" and current_user.id != student_user_id:
        raise HTTPException(status_code=403, detail="Cannot view other students projects")
    elif current_user.role == "mentor":
        mapping = db.query(MentorStudentMap).filter(
            MentorStudentMap.mentor_id == current_user.mentor_profile.id,
            MentorStudentMap.student_id == student.student_profile.id
        ).first()
        if not mapping:
             raise HTTPException(status_code=403, detail="Not assigned to this student")

    projects = db.query(Project).filter(Project.student_id == student.student_profile.id).order_by(Project.submitted_on.desc()).all()
    return [{
        "id": p.id,
        "title": p.title,
        "file_url": p.file_url,
        "submitted_on": p.submitted_on,
        "marks": p.marks,
        "status": p.status
    } for p in projects]

@router.get("/mentor")
def get_mentor_projects(db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    mappings = db.query(MentorStudentMap).filter(MentorStudentMap.mentor_id == current_user.mentor_profile.id).all()
    student_ids = [m.student_id for m in mappings]
    if not student_ids:
        return []
    
    projects = db.query(Project).filter(Project.student_id.in_(student_ids)).order_by(Project.submitted_on.desc()).all()
    result = []
    for p in projects:
        result.append({
            "id": p.id,
            "student_name": p.student.user.name,
            "student_roll": p.student.roll_no,
            "section": p.student.section,
            "title": p.title,
            "file_url": p.file_url,
            "submitted_on": p.submitted_on,
            "marks": p.marks,
            "status": p.status
        })
    return result

@router.put("/evaluate/{project_id}", dependencies=[Depends(verify_csrf)])
def evaluate_project(project_id: int, data: ProjectEvaluateData, db: Session = Depends(get_db), current_user: User = Depends(get_current_mentor)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    mapping = db.query(MentorStudentMap).filter(
        MentorStudentMap.mentor_id == current_user.mentor_profile.id,
        MentorStudentMap.student_id == project.student_id
    ).first()

    if not mapping:
        raise HTTPException(status_code=403, detail="Not assigned to this student")

    project.marks = data.marks
    project.status = "Evaluated"
    project.evaluator_id = current_user.mentor_profile.id
    db.commit()
    return {"message": "Project evaluated successfully"}
