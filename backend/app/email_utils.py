import smtplib
from email.message import EmailMessage
import os
from dotenv import load_dotenv

load_dotenv()

SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

def send_credentials_email(recipient_email: str, recipient_name: str, role: str, temp_password: str):
    """
    Sends an email with the login credentials to the user.
    """
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        # Fallback for development if no email is configured
        print("\n" + "="*50)
        print(f"📧 [MOCK EMAIL SENT TO {recipient_email}]")
        print(f"Subject: Welcome to Mentor Management System - Your Login Details")
        print(f"Body:\nHello {recipient_name},\nYour {role} account has been created.\nPassword: {temp_password}")
        print("="*50 + "\n")
        return

    try:
        msg = EmailMessage()
        msg['Subject'] = 'Welcome to Mentor Management System - Your Login Details'
        msg['From'] = SMTP_USERNAME
        msg['To'] = recipient_email

        content = f"""Hello {recipient_name},

Your {role} account for the Mentor Management System has been created successfully.

Here are your temporary login credentials:
Email: {recipient_email}
Password: {temp_password}

Please log in and change your password as soon as possible.

Best Regards,
Admin Team
"""
        msg.set_content(content)

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
            
    except Exception as e:
        print(f"⚠️ Failed to send email to {recipient_email}: {e}")

def _send_email_base(recipient_email: str, subject: str, content: str):
    """Helper method to send an email or print it to console if unconfigured."""
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        print("\n" + "="*50)
        print(f"📧 [MOCK EMAIL SENT TO {recipient_email}]")
        print(f"Subject: {subject}")
        print(f"Body:\n{content}")
        print("="*50 + "\n")
        return

    try:
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = SMTP_USERNAME
        msg['To'] = recipient_email
        msg.set_content(content)

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as e:
        print(f"⚠️ Failed to send email to {recipient_email}: {e}")

def send_assignment_email(student_email: str, student_name: str, mentor_name: str):
    subject = "You have been assigned a Mentor!"
    content = f"Hello {student_name},\n\nYou have been officially assigned a mentor in the Mentor Management System.\n\nYour new mentor is: Dr. / Prof. {mentor_name}.\n\nPlease check your student dashboard to submit projects or request leaves.\n\nBest Regards,\nAdmin Team"
    _send_email_base(student_email, subject, content)

def send_mentor_assignment_email(mentor_email: str, mentor_name: str, student_name: str, student_roll: str):
    subject = "A new student has been assigned to you!"
    content = f"Hello {mentor_name},\n\nThe admin has assigned a new student to your mentorship.\n\nStudent: {student_name}\nRoll No: {student_roll}\n\nYou can now track their projects, remarks, and approve their leaves from your Dashboard.\n\nBest Regards,\nAdmin Team"
    _send_email_base(mentor_email, subject, content)

def send_leave_request_email(mentor_email: str, mentor_name: str, student_name: str, start_date: str, end_date: str, reason: str):
    subject = "New Leave Request Submitted"
    content = f"Hello {mentor_name},\n\nYour assigned student, {student_name}, has submitted a leave request.\n\nDates: {start_date} to {end_date}\nReason: {reason}\n\nPlease review and approve/reject this request from your Mentor Dashboard.\n\nBest Regards,\nMentor Management System"
    _send_email_base(mentor_email, subject, content)

def send_leave_status_email(student_email: str, student_name: str, status: str, start_date: str, end_date: str):
    subject = f"Leave Request {status}"
    content = f"Hello {student_name},\n\nYour leave request for dates {start_date} to {end_date} has been {status} by your mentor.\n\nYou can view the details on your Student Dashboard.\n\nBest Regards,\nMentor Management System"
    _send_email_base(student_email, subject, content)

def send_otp_email(recipient_email: str, recipient_name: str, otp: str):
    """Sends a password-reset OTP email."""
    subject = "🔐 Password Reset OTP - Mentor Management System"
    content = f"""Hello {recipient_name},

We received a request to reset your password for the Mentor Management System.

Your One-Time Password (OTP) is:

  ═══════════════
      {otp}
  ═══════════════

This OTP is valid for 10 minutes. Do NOT share it with anyone.

If you did not request a password reset, please ignore this email — your account remains secure.

Best Regards,
Mentor Management System Team
"""
    _send_email_base(recipient_email, subject, content)

