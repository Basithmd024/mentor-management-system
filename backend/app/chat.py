from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Message, MentorStudentMap, MentorProfile, StudentProfile, ParentProfile
from app.auth import get_current_user, verify_csrf
from pydantic import BaseModel
import datetime

router = APIRouter(tags=["chat"])

@router.get("/unread-count")
def get_unread_count(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return the total number of messages received by the current user (simple unread proxy)."""
    count = db.query(Message).filter(Message.receiver_id == current_user.id).count()
    return {"unread": count}

class MessageCreate(BaseModel):
    receiver_id: int
    content: str


def resolve_receiver_user(db: Session, receiver_id: int, expected_roles: list[str]):
    """Resolve receiver from user id first, then fallback to profile id variants."""
    receiver = db.query(User).filter(User.id == receiver_id).first()
    if receiver and receiver.role in expected_roles:
        return receiver

    if "mentor" in expected_roles:
        mp = db.query(MentorProfile).filter(MentorProfile.id == receiver_id).first()
        if mp and mp.user and mp.user.role == "mentor":
            return mp.user

    if "student" in expected_roles:
        sp = db.query(StudentProfile).filter(StudentProfile.id == receiver_id).first()
        if sp and sp.user and sp.user.role == "student":
            return sp.user

    if "parent" in expected_roles:
        pp = db.query(ParentProfile).filter(ParentProfile.id == receiver_id).first()
        if pp and pp.user and pp.user.role == "parent":
            return pp.user

    return None

@router.post("/send", dependencies=[Depends(verify_csrf)])
def send_message(data: MessageCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Verify mapping logic: Only mentor sending to mapped student or vice versa
    receiver = None

    if current_user.role == "mentor":
        # Ensure student or parent is mapped to mentor
        receiver = resolve_receiver_user(db, data.receiver_id, ["student", "parent"])
        if not receiver:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid receiver")
        
        student_id = receiver.student_profile.id if receiver.role == "student" else receiver.parent_profile.student_id
        mapping = db.query(MentorStudentMap).filter(
            MentorStudentMap.mentor_id == current_user.mentor_profile.id,
            MentorStudentMap.student_id == student_id
        ).first()
        if not mapping:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not assigned to this user's student")

    elif current_user.role == "student":
        # Ensure mentor is mapped to student
        receiver = resolve_receiver_user(db, data.receiver_id, ["mentor"])
        if not receiver:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid receiver")
        mapping = db.query(MentorStudentMap).filter(
            MentorStudentMap.student_id == current_user.student_profile.id,
            MentorStudentMap.mentor_id == receiver.mentor_profile.id
        ).first()
        if not mapping:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not assigned to this mentor")

    elif current_user.role == "parent":
        # Ensure mentor is mapped to parent's student
        receiver = resolve_receiver_user(db, data.receiver_id, ["mentor"])
        if not receiver:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid receiver")
        mapping = db.query(MentorStudentMap).filter(
            MentorStudentMap.student_id == current_user.parent_profile.student_id,
            MentorStudentMap.mentor_id == receiver.mentor_profile.id
        ).first()
        if not mapping:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not assigned to this mentor")

    else: # Admin can message anyone basically, although arguably admin shouldn't be chatting
        pass

    new_msg = Message(
        sender_id=current_user.id,
        receiver_id=receiver.id if receiver else data.receiver_id,
        content=data.content
    )
    db.add(new_msg)
    db.commit()
    db.refresh(new_msg)
    return {"message": "Message sent", "data": {"id": new_msg.id, "content": new_msg.content, "timestamp": new_msg.timestamp}}

@router.get("/history/{other_user_id}")
def get_chat_history(other_user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Basic retrieval logic: messages between user A and user B
    messages = db.query(Message).filter(
        (Message.sender_id == current_user.id) & (Message.receiver_id == other_user_id) |
        (Message.sender_id == other_user_id) & (Message.receiver_id == current_user.id)
    ).order_by(Message.timestamp.asc()).all()
    
    return [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "receiver_id": m.receiver_id,
            "content": m.content,
            "timestamp": m.timestamp
        }
        for m in messages
    ]
