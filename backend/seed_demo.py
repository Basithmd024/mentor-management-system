"""
seed_demo.py — Add demo data: 5 Mentors, 10 Students, 10 Parents + Assignments
Run: python seed_demo.py
Safe: Skips any user that already exists.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal
from app.models import User, MentorProfile, StudentProfile, ParentProfile, MentorStudentMap
from app.auth import get_password_hash

db = SessionLocal()
PASSWORD = "12345"
hashed = get_password_hash(PASSWORD)

def get_or_create_user(name, email, role):
    u = db.query(User).filter(User.email == email).first()
    if u:
        return u, False
    u = User(name=name, email=email, password=hashed, role=role)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u, True

def get_or_create_mentor(name, email, dept):
    user, created = get_or_create_user(name, email, "mentor")
    mp = db.query(MentorProfile).filter(MentorProfile.user_id == user.id).first()
    if not mp:
        mp = MentorProfile(user_id=user.id, department=dept)
        db.add(mp)
        db.commit()
        db.refresh(mp)
    tag = "✅ NEW" if created else "⏩ EXISTS"
    print(f"  {tag} Mentor: {name} ({email}) — {dept}")
    return mp

def get_or_create_student(name, email, roll, branch, year, section):
    existing_roll = db.query(StudentProfile).filter(StudentProfile.roll_no == roll).first()
    if existing_roll:
        print(f"  ⏩ EXISTS Student: {name} ({email}) Roll:{roll}")
        return existing_roll
    user, created = get_or_create_user(name, email, "student")
    sp = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    if not sp:
        sp = StudentProfile(user_id=user.id, roll_no=roll, branch=branch, year=year, section=section)
        db.add(sp)
        db.commit()
        db.refresh(sp)
    tag = "✅ NEW" if created else "⏩ EXISTS"
    print(f"  {tag} Student: {name} ({email}) Roll:{roll}")
    return sp

def get_or_create_parent(name, email, student_id):
    user, created = get_or_create_user(name, email, "parent")
    pp = db.query(ParentProfile).filter(ParentProfile.user_id == user.id).first()
    if not pp:
        pp = ParentProfile(user_id=user.id, student_id=student_id)
        db.add(pp)
        db.commit()
        db.refresh(pp)
    tag = "✅ NEW" if created else "⏩ EXISTS"
    print(f"  {tag} Parent: {name} ({email})")
    return pp

def assign(mentor, student):
    existing = db.query(MentorStudentMap).filter(
        MentorStudentMap.mentor_id == mentor.id,
        MentorStudentMap.student_id == student.id
    ).first()
    if existing:
        print(f"  ⏩ Already assigned: {student.user.name} → {mentor.user.name}")
        return
    m = MentorStudentMap(mentor_id=mentor.id, student_id=student.id)
    db.add(m)
    db.commit()
    print(f"  ✅ Assigned: {student.user.name} → {mentor.user.name}")


print("=" * 55)
print("   ADDING DEMO DATA FOR CLASS PRESENTATION")
print("=" * 55)

# ── 5 MENTORS ──
print("\n🧑‍🏫 MENTORS:")
m1 = get_or_create_mentor("Dr. Ramesh Kumar",    "ramesh@demo.com",    "Computer Science")
m2 = get_or_create_mentor("Prof. Anitha Sharma",  "anitha@demo.com",    "Electronics")
m3 = get_or_create_mentor("Dr. Vijay Prakash",    "vijay@demo.com",     "Mechanical")
m4 = get_or_create_mentor("Dr. Sunita Verma",     "sunita@demo.com",    "Information Technology")
m5 = get_or_create_mentor("Prof. Arjun Patel",    "arjun@demo.com",     "Civil Engineering")
mentors = [m1, m2, m3, m4, m5]

# ── 10 STUDENTS + 10 PARENTS ──
print("\n🎓 STUDENTS & 👪 PARENTS:")
students_data = [
    ("Arun Kumar",     "arun@demo.com",     "2026CS101", "CSE",  "2", "A", "Mr. Suresh Kumar",    "suresh@demo.com"),
    ("Priya Nair",     "priya@demo.com",    "2026CS102", "CSE",  "2", "A", "Mrs. Latha Nair",     "latha@demo.com"),
    ("Ravi Shankar",   "ravi@demo.com",     "2026EC201", "ECE",  "3", "B", "Mr. Mohan Shankar",   "mohan@demo.com"),
    ("Sneha Reddy",    "sneha@demo.com",    "2026ME301", "MECH", "1", "A", "Mr. Venkat Reddy",    "venkat@demo.com"),
    ("Karthik Raj",    "karthik@demo.com",  "2026CS103", "CSE",  "2", "B", "Mrs. Meena Raj",      "meena@demo.com"),
    ("Divya Menon",    "divya@demo.com",    "2026IT104", "IT",   "3", "A", "Mr. Rajesh Menon",    "rajesh@demo.com"),
    ("Akash Singh",    "akash@demo.com",    "2026CE201", "CIVIL","2", "A", "Mrs. Kavita Singh",   "kavita@demo.com"),
    ("Meera Joshi",    "meera@demo.com",    "2026CS105", "CSE",  "1", "A", "Mr. Deepak Joshi",    "deepak@demo.com"),
    ("Rohit Verma",    "rohit@demo.com",    "2026EC202", "ECE",  "2", "B", "Mrs. Sunita Devi",    "sunitad@demo.com"),
    ("Anjali Gupta",   "anjali@demo.com",   "2026IT106", "IT",   "3", "B", "Mr. Rakesh Gupta",    "rakesh@demo.com"),
]

students = []
for name, email, roll, branch, year, sec, pname, pemail in students_data:
    sp = get_or_create_student(name, email, roll, branch, year, sec)
    students.append(sp)
    get_or_create_parent(pname, pemail, sp.id)

# ── ASSIGNMENTS (2 students per mentor) ──
print("\n🔗 MENTOR-STUDENT ASSIGNMENTS:")
for i, sp in enumerate(students):
    mentor = mentors[i % len(mentors)]
    assign(mentor, sp)

db.close()

print("\n" + "=" * 55)
print("   🎉 ALL DEMO DATA READY!")
print("=" * 55)
print(f"""
┌─────────────────────────────────────────────────────┐
│  ALL DEMO ACCOUNTS PASSWORD: {PASSWORD}                  │
├─────────┬──────────────────────┬────────────────────┤
│  ROLE   │  EMAIL               │  NAME              │
├─────────┼──────────────────────┼────────────────────┤
│  Admin  │  admin@sys.com       │  Admin (pwd:admin123)│
├─────────┼──────────────────────┼────────────────────┤
│  Mentor │  ramesh@demo.com     │  Dr. Ramesh Kumar   │
│  Mentor │  anitha@demo.com     │  Prof. Anitha       │
│  Mentor │  vijay@demo.com      │  Dr. Vijay Prakash  │
│  Mentor │  sunita@demo.com     │  Dr. Sunita Verma   │
│  Mentor │  arjun@demo.com      │  Prof. Arjun Patel  │
├─────────┼──────────────────────┼────────────────────┤
│  Student│  arun@demo.com       │  Arun Kumar         │
│  Student│  priya@demo.com      │  Priya Nair         │
│  Student│  ravi@demo.com       │  Ravi Shankar       │
│  Student│  sneha@demo.com      │  Sneha Reddy        │
│  Student│  karthik@demo.com    │  Karthik Raj        │
│  Student│  divya@demo.com      │  Divya Menon        │
│  Student│  akash@demo.com      │  Akash Singh        │
│  Student│  meera@demo.com      │  Meera Joshi        │
│  Student│  rohit@demo.com      │  Rohit Verma        │
│  Student│  anjali@demo.com     │  Anjali Gupta       │
├─────────┼──────────────────────┼────────────────────┤
│  Parent │  suresh@demo.com     │  Mr. Suresh Kumar   │
│  Parent │  latha@demo.com      │  Mrs. Latha Nair    │
│  Parent │  mohan@demo.com      │  Mr. Mohan Shankar  │
│  Parent │  venkat@demo.com     │  Mr. Venkat Reddy   │
│  Parent │  meena@demo.com      │  Mrs. Meena Raj     │
│  Parent │  rajesh@demo.com     │  Mr. Rajesh Menon   │
│  Parent │  kavita@demo.com     │  Mrs. Kavita Singh  │
│  Parent │  deepak@demo.com     │  Mr. Deepak Joshi   │
│  Parent │  sunitad@demo.com    │  Mrs. Sunita Devi   │
│  Parent │  rakesh@demo.com     │  Mr. Rakesh Gupta   │
└─────────┴──────────────────────┴────────────────────┘

ASSIGNMENTS:
  Dr. Ramesh Kumar    → Arun Kumar, Divya Menon
  Prof. Anitha Sharma → Priya Nair, Akash Singh
  Dr. Vijay Prakash   → Ravi Shankar, Meera Joshi
  Dr. Sunita Verma    → Sneha Reddy, Rohit Verma
  Prof. Arjun Patel   → Karthik Raj, Anjali Gupta
""")
