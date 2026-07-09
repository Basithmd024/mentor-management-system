import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import get_db
# IT IS VERY IMPORTANT to import `Base` straight from `app.models` or ensure all models are imported, 
# else `Base.metadata.create_all` will literally create 0 tables.
from app.models import Base, User
from app.auth import get_password_hash

from sqlalchemy.pool import StaticPool

# Set up an in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, 
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def setup_database():
    # Disable slowapi global rate limits during isolated tests
    app.state.limiter.enabled = False

    # Create all tables in the test database
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = TestingSessionLocal()
    # Seed users for tests
    admin_user = User(
        name="Admin Test",
        email="admin@test.com",
        password=get_password_hash("adminpass"),
        role="admin"
    )
    student_user = User(
        name="Student Test",
        email="student@test.com",
        password=get_password_hash("studentpass"),
        role="student"
    )
    db.add(admin_user)
    db.add(student_user)
    db.commit()

    from app.models import StudentProfile
    db.refresh(student_user)
    student_profile = StudentProfile(
        user_id=student_user.id,
        roll_no="TESTRO11",
        branch="CSE",
        year="3",
        section="A"
    )
    db.add(student_profile)
    db.commit()
    db.close()
    
    yield
    # Drop all tables after tests
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="module")
def db_session(setup_database):
    """Provides a database session for a test module."""
    db = TestingSessionLocal()
    yield db
    db.close()

@pytest.fixture(scope="module")
def client(db_session):
    """Provides a TestClient with the database dependency overridden."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    # Clean up overrides after testing
    app.dependency_overrides.clear()
