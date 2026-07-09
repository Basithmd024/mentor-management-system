from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
import csv
import codecs

from app.database import get_db
from app.models import User, MentorProfile, StudentProfile, MentorStudentMap, Department, Course, ParentProfile
from app.auth import get_password_hash, get_current_admin, verify_csrf
from app.telegram_client import send_telegram_message
from app.email_utils import send_credentials_email
import secrets
import string

router = APIRouter(tags=["Admin"])

class AddMentorData(BaseModel):
    name: str
    email: str
    department: str

class AddStudentData(BaseModel):
    name: str
    email: str
    roll_no: str
    branch: str
    year: str
    section: str
    parent_name: str
    parent_email: str

class AssignStudentData(BaseModel):
    mentor_id: int
    student_id: int

class AddParentData(BaseModel):
    name: str
    email: str
    student_id: int


def generate_temp_password(length: int = 5) -> str:
    """Generate a numeric temporary password of the given length."""
    digits = string.digits
    return "".join(secrets.choice(digits) for _ in range(length))

@router.post("/add-mentor", dependencies=[Depends(verify_csrf)])
def add_mentor(data: AddMentorData, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    temp_password = generate_temp_password()

    user = User(
        name=data.name,
        email=data.email,
        password=get_password_hash(temp_password),
        role="mentor"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    mentor = MentorProfile(
        user_id=user.id,
        department=data.department
    )
    db.add(mentor)
    db.commit()
    db.refresh(mentor)

    # Best-effort Telegram notification (include generated password)
    try:
        message = (
            f"New mentor added:\n"
            f"Name: {user.name}\n"
            f"Email: {user.email}\n"
            f"Department: {mentor.department}"
        )
        send_telegram_message(message)
    except Exception:
        # Do not block admin flow if Telegram fails
        pass

    # Best-effort email credentials (do not block admin flow if SMTP fails)
    try:
        send_credentials_email(
            recipient_email=user.email,
            recipient_name=user.name,
            role="mentor",
            temp_password=temp_password
        )
    except Exception:
        pass

    return {"message": "Mentor added successfully", "mentor_id": mentor.id, "temporary_password": temp_password}

@router.post("/add-student", dependencies=[Depends(verify_csrf)])
def add_student(data: AddStudentData, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    # Check for duplicate roll number
    if db.query(StudentProfile).filter(StudentProfile.roll_no == data.roll_no).first():
        raise HTTPException(status_code=400, detail="Roll number already exists")

    if db.query(User).filter(User.email == data.parent_email).first():
        raise HTTPException(status_code=400, detail="Parent email already registered")

    # TODO: Replace with email-based password setup flow in production
    temp_password = generate_temp_password()

    user = User(
        name=data.name,
        email=data.email,
        password=get_password_hash(temp_password),
        role="student"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    student = StudentProfile(
        user_id=user.id,
        roll_no=data.roll_no,
        branch=data.branch,
        year=data.year,
        section=data.section
    )
    db.add(student)
    db.commit()
    db.refresh(student)

    # Best-effort Telegram notification (include temporary password)
    try:
        message = (
            f"New student added:\n"
            f"Name: {user.name}\n"
            f"Email: {user.email}\n"
            f"Password: {temp_password}\n"
            f"Roll No: {student.roll_no}\n"
            f"Section: {student.section}"
        )
        send_telegram_message(message)
    except Exception:
        pass

    # Send email credentials
    try:
        send_credentials_email(
            recipient_email=user.email,
            recipient_name=user.name,
            role="student",
            temp_password=temp_password
        )
    except Exception:
        pass

    # Create Parent
    parent_temp_password = generate_temp_password()
    parent_user = User(
        name=data.parent_name,
        email=data.parent_email,
        password=get_password_hash(parent_temp_password),
        role="parent"
    )
    db.add(parent_user)
    db.commit()
    db.refresh(parent_user)

    parent_profile = ParentProfile(
        user_id=parent_user.id,
        student_id=student.id
    )
    db.add(parent_profile)
    db.commit()

    # Send email credentials to Parent
    try:
        send_credentials_email(
            recipient_email=parent_user.email,
            recipient_name=parent_user.name,
            role="parent",
            temp_password=parent_temp_password
        )
    except Exception:
        pass

    return {
        "message": "Student and Parent added successfully",
        "temporary_password": temp_password,
        "student_id": student.id,
        "parent_email": parent_user.email,
        "parent_temporary_password": parent_temp_password
    }

@router.post("/add-parent", dependencies=[Depends(verify_csrf)])
def add_parent(data: AddParentData, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    student = db.query(StudentProfile).filter(StudentProfile.id == data.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    temp_password = generate_temp_password()

    user = User(
        name=data.name,
        email=data.email,
        password=get_password_hash(temp_password),
        role="parent"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    parent = ParentProfile(
        user_id=user.id,
        student_id=student.id
    )
    db.add(parent)
    db.commit()
    db.refresh(parent)

    try:
        message = (
            f"New parent added:\n"
            f"Name: {user.name}\n"
            f"Email: {user.email}\n"
            f"Student Roll: {student.roll_no}"
        )
        send_telegram_message(message)
    except Exception:
        pass

    try:
        send_credentials_email(
            recipient_email=user.email,
            recipient_name=user.name,
            role="parent",
            temp_password=temp_password
        )
    except Exception:
        pass

    return {
        "message": "Parent added successfully",
        "temporary_password": temp_password,
        "parent_id": parent.id
    }

@router.post("/add-students-csv", dependencies=[Depends(verify_csrf)])
def add_students_csv(file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a CSV.")
    
    try:
        csv_reader = csv.DictReader(codecs.iterdecode(file.file, 'utf-8-sig'))
    except Exception as e:
        raise HTTPException(status_code=400, detail="Could not read CSV file")
        
    required_cols = {'name', 'email', 'roll_no', 'branch', 'year', 'section'}
    if not csv_reader.fieldnames or not required_cols.issubset(set(csv_reader.fieldnames)):
        raise HTTPException(status_code=400, detail=f"CSV missing required columns. Needed: {', '.join(required_cols)}")

    successful = 0
    skipped = 0
    errors = []

    for idx, row in enumerate(csv_reader, start=2):
        name = row.get('name', '').strip()
        email = row.get('email', '').strip()
        roll_no = row.get('roll_no', '').strip()
        branch = row.get('branch', 'CSE').strip()
        year = row.get('year', '1').strip()
        section = row.get('section', 'CSE-A').strip()

        if not name or not email or not roll_no:
            skipped += 1
            errors.append(f"Row {idx}: Missing name, email, or roll_no")
            continue

        if db.query(User).filter(User.email == email).first():
            skipped += 1
            errors.append(f"Row {idx}: Email '{email}' already registered")
            continue
            
        if db.query(StudentProfile).filter(StudentProfile.roll_no == roll_no).first():
            skipped += 1
            errors.append(f"Row {idx}: Roll Number '{roll_no}' already exists")
            continue

        temp_password = generate_temp_password()
        
        user = User(
            name=name,
            email=email,
            password=get_password_hash(temp_password),
            role="student"
        )
        db.add(user)
        db.flush() # flush to get user.id

        student = StudentProfile(
            user_id=user.id,
            roll_no=roll_no,
            branch=branch,
            year=year,
            section=section
        )
        db.add(student)
        
        # Best effort telegram, skip for bulk normally but left here as requested schema
        try:
            send_telegram_message(
                f"New student added (Bulk CSV):\n"
                f"Password: {temp_password}\n"
                f"Roll No: {roll_no}"
            )
        except Exception:
            pass
            
        # Send credentials email directly for each valid CSV row
        send_credentials_email(
            recipient_email=email,
            recipient_name=name,
            role="student",
            temp_password=temp_password
        )

        successful += 1

    db.commit()

    return {
        "message": f"Bulk import complete: {successful} added, {skipped} skipped.",
        "successful": successful,
        "skipped": skipped,
        "errors": errors[:10] # send top 10 errors
    }

@router.post("/add-mentors-csv", dependencies=[Depends(verify_csrf)])
def add_mentors_csv(file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a CSV.")

    try:
        csv_reader = csv.DictReader(codecs.iterdecode(file.file, 'utf-8-sig'))
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read CSV file")

    required_cols = {'name', 'email'}
    if not csv_reader.fieldnames or not required_cols.issubset(set(csv_reader.fieldnames)):
        raise HTTPException(status_code=400, detail=f"CSV missing required columns. Needed: name, email (department optional)")

    successful = 0
    skipped = 0
    errors = []

    for idx, row in enumerate(csv_reader, start=2):
        name = row.get('name', '').strip()
        email = row.get('email', '').strip()
        department = row.get('department', '').strip()

        if not name or not email:
            skipped += 1
            errors.append(f"Row {idx}: Missing name or email")
            continue

        if db.query(User).filter(User.email == email).first():
            skipped += 1
            errors.append(f"Row {idx}: Email '{email}' already registered")
            continue

        temp_password = generate_temp_password()

        user = User(
            name=name,
            email=email,
            password=get_password_hash(temp_password),
            role="mentor"
        )
        db.add(user)
        db.flush()

        mentor = MentorProfile(user_id=user.id, department=department)
        db.add(mentor)

        try:
            send_telegram_message(
                f"New mentor added (Bulk CSV):\nName: {name}\nEmail: {email}\nDepartment: {department}"
            )
        except Exception:
            pass

        try:
            send_credentials_email(
                recipient_email=email,
                recipient_name=name,
                role="mentor",
                temp_password=temp_password
            )
        except Exception:
            pass

        successful += 1

    db.commit()

    return {
        "message": f"Bulk import complete: {successful} added, {skipped} skipped.",
        "successful": successful,
        "skipped": skipped,
        "errors": errors[:10]
    }


@router.post("/assign-student", dependencies=[Depends(verify_csrf)])
def assign_student(data: AssignStudentData, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    mapping = MentorStudentMap(
        mentor_id=data.mentor_id,
        student_id=data.student_id
    )
    db.add(mapping)
    db.commit()

    # Dispatch assignment emails
    from app.email_utils import send_assignment_email, send_mentor_assignment_email
    mentor_profile = db.query(MentorProfile).filter(MentorProfile.id == data.mentor_id).first()
    student_profile = db.query(StudentProfile).filter(StudentProfile.id == data.student_id).first()

    if mentor_profile and student_profile:
        send_assignment_email(
            student_email=student_profile.user.email, 
            student_name=student_profile.user.name, 
            mentor_name=mentor_profile.user.name
        )
        send_mentor_assignment_email(
            mentor_email=mentor_profile.user.email, 
            mentor_name=mentor_profile.user.name, 
            student_name=student_profile.user.name, 
            student_roll=student_profile.roll_no
        )

    return {"message": "Student assigned to mentor"}

@router.get("/mentors")
def list_mentors(db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    mentors = db.query(MentorProfile).all()
    result = []
    for m in mentors:
        result.append({
            "id": m.id,
            "name": m.user.name,
            "email": m.user.email,
            "department": m.department
        })
    return result

@router.get("/students")
def list_students(db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    students = db.query(StudentProfile).all()
    result = []
    for s in students:
        result.append({
            "id": s.id,
            "name": s.user.name,
            "email": s.user.email,
            "roll_no": s.roll_no,
            "branch": s.branch,
            "year": s.year,
            "section": s.section
        })
    return result

@router.get("/parents")
def list_parents(db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    parents = db.query(ParentProfile).all()
    result = []
    for p in parents:
        result.append({
            "id": p.id,
            "name": p.user.name,
            "email": p.user.email,
            "student_name": p.student.user.name,
            "student_roll": p.student.roll_no
        })
    return result

# ── Department Schemas ──
class DepartmentData(BaseModel):
    name: str
    code: str = ""
    description: str = ""

# ── Course Schemas ──
class CourseData(BaseModel):
    name: str
    code: str
    department: str = ""
    credits: int = 0
    course_type: str = "Core"

# ── Department CRUD ──

@router.get("/departments")
def list_departments(db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    depts = db.query(Department).order_by(Department.name).all()
    return [{"id": d.id, "name": d.name, "code": d.code or "", "description": d.description or ""} for d in depts]

@router.post("/departments", dependencies=[Depends(verify_csrf)])
def create_department(data: DepartmentData, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    if db.query(Department).filter(Department.name == data.name).first():
        raise HTTPException(status_code=400, detail="Department already exists")
    dept = Department(name=data.name, code=data.code, description=data.description)
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return {"id": dept.id, "name": dept.name, "code": dept.code, "description": dept.description}

@router.put("/departments/{dept_id}", dependencies=[Depends(verify_csrf)])
def update_department(dept_id: int, data: DepartmentData, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    dept = db.query(Department).filter(Department.id == dept_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    dept.name = data.name
    dept.code = data.code
    dept.description = data.description
    db.commit()
    db.refresh(dept)
    return {"id": dept.id, "name": dept.name, "code": dept.code, "description": dept.description}

@router.delete("/departments/{dept_id}", dependencies=[Depends(verify_csrf)])
def delete_department(dept_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    dept = db.query(Department).filter(Department.id == dept_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    db.delete(dept)
    db.commit()
    return {"message": "Department deleted"}

# ── Course CRUD ──

@router.get("/courses")
def list_courses(db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    courses = db.query(Course).order_by(Course.name).all()
    return [{"id": c.id, "name": c.name, "code": c.code, "department": c.department or "", "credits": c.credits or 0, "course_type": c.course_type or "Core"} for c in courses]

@router.post("/courses", dependencies=[Depends(verify_csrf)])
def create_course(data: CourseData, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    if db.query(Course).filter(Course.code == data.code).first():
        raise HTTPException(status_code=400, detail="Course code already exists")
    course = Course(name=data.name, code=data.code, department=data.department, credits=data.credits, course_type=data.course_type)
    db.add(course)
    db.commit()
    db.refresh(course)
    return {"id": course.id, "name": course.name, "code": course.code, "department": course.department, "credits": course.credits, "course_type": course.course_type}

@router.put("/courses/{course_id}", dependencies=[Depends(verify_csrf)])
def update_course(course_id: int, data: CourseData, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    course.name = data.name
    course.code = data.code
    course.department = data.department
    course.credits = data.credits
    course.course_type = data.course_type
    db.commit()
    db.refresh(course)
    return {"id": course.id, "name": course.name, "code": course.code, "department": course.department, "credits": course.credits, "course_type": course.course_type}

@router.delete("/courses/{course_id}", dependencies=[Depends(verify_csrf)])
def delete_course(course_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    db.delete(course)
    db.commit()
    return {"message": "Course deleted"}
