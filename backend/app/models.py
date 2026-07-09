from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Date, Text
from sqlalchemy.orm import relationship
import datetime
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)
    role = Column(String, nullable=False) # 'admin', 'mentor', 'student', 'parent'

    student_profile = relationship("StudentProfile", back_populates="user", uselist=False)
    mentor_profile = relationship("MentorProfile", back_populates="user", uselist=False)
    parent_profile = relationship("ParentProfile", back_populates="user", uselist=False)

class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)

    roll_no = Column(String, nullable=False, unique=True, index=True)
    branch = Column(String)
    year = Column(String)
    section = Column(String)

    user = relationship("User", back_populates="student_profile")
    mento_mappings = relationship("MentorStudentMap", back_populates="student")
    parent_profile = relationship("ParentProfile", back_populates="student", uselist=False)

class ParentProfile(Base):
    __tablename__ = "parent_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)

    user = relationship("User", back_populates="parent_profile")
    student = relationship("StudentProfile", back_populates="parent_profile")

class MentorProfile(Base):
    __tablename__ = "mentor_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)

    department = Column(String)

    user = relationship("User", back_populates="mentor_profile")
    student_mappings = relationship("MentorStudentMap", back_populates="mentor")

class MentorStudentMap(Base):
    __tablename__ = "mentor_student_map"

    id = Column(Integer, primary_key=True, index=True)
    mentor_id = Column(Integer, ForeignKey("mentor_profiles.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)

    mentor = relationship("MentorProfile", back_populates="student_mappings")
    student = relationship("StudentProfile", back_populates="mento_mappings")

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    receiver_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))

    sender = relationship("User", foreign_keys=[sender_id])
    receiver = relationship("User", foreign_keys=[receiver_id])

class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)
    date = Column(Date, nullable=False, default=datetime.date.today)
    status = Column(String, nullable=False) # 'Present', 'Absent'

    student = relationship("StudentProfile")

class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="Pending") # 'Pending', 'Approved', 'Rejected'

    student = relationship("StudentProfile")

class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    code = Column(String)
    description = Column(String)

class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    code = Column(String, nullable=False, unique=True)
    department = Column(String)
    credits = Column(Integer)
    course_type = Column(String, default="Core")  # 'Core' or 'Elective'

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)
    title = Column(String, nullable=False)
    file_url = Column(String)
    submitted_on = Column(Date, default=datetime.date.today)
    marks = Column(Integer)
    status = Column(String, default="Pending") # 'Pending', 'Submitted', 'Evaluated'
    evaluator_id = Column(Integer, ForeignKey("mentor_profiles.id"))

    student = relationship("StudentProfile")
    evaluator = relationship("MentorProfile")

class Remark(Base):
    __tablename__ = "remarks"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)
    mentor_id = Column(Integer, ForeignKey("mentor_profiles.id"), nullable=False)
    type = Column(String, nullable=False) # 'academic', 'attendance', 'behavior'
    priority = Column(String, default="medium") # 'low', 'medium', 'high'
    remark_text = Column(Text, nullable=False)
    date = Column(Date, default=datetime.date.today)

    student = relationship("StudentProfile")
    mentor = relationship("MentorProfile")

class Mark(Base):
    __tablename__ = "marks"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    marks_obtained = Column(Integer, nullable=False)
    max_marks = Column(Integer, default=100)

    student = relationship("StudentProfile")
    course = relationship("Course")

