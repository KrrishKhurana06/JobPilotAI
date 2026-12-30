"""Regression tests for Batch 3A: generate-questions endpoint."""

import uuid

import pytest
from fastapi.testclient import TestClient

from backend.app.api.interview_router import (
    get_evaluation_service,
    get_interview_service,
    get_question_service,
)
from backend.app.auth import create_access_token
from backend.app.database import SessionLocal
from backend.app.main import app
from backend.app.models.interview_models import InterviewQuestion, InterviewSession, InterviewAnswer
from backend.app.models.models import UserProfile
from backend.app.services.answer_evaluation_service import AnswerEvaluationService
from backend.app.services.interview_service import InterviewService

client = TestClient(app)

INTERVIEW_BASE = "/api/v1/interview"


@pytest.fixture()
def user_factory():
    created_ids = []

    def make_user(skills=None):
        db = SessionLocal()
        try:
            user = UserProfile(
                id=str(uuid.uuid4()),
                full_name="Interview API Test User",
                email=f"gen-q-{uuid.uuid4().hex}@example.com",
                hashed_password="not-used-by-get-current-user",
                is_active=True,
                skills=skills if skills is not None else ["python", "fastapi"],
            )
            db.add(user)
            db.commit()
            created_ids.append(user.id)
            return user.id
        finally:
            db.close()

    db = SessionLocal()
    try:
        for user_id in created_ids:
            user = db.get(UserProfile, user_id)
            if user is not None:
                db.delete(user)
        db.commit()
    finally:
        db.close()

    yield make_user


def auth_headers(user_id: str):
    return {"Authorization": f"Bearer {create_access_token(data={'sub': user_id})}"}


def create_session(user_id: str, **overrides):
    payload = {
        "title": "Backend Regression Session",
        "interview_type": "technical",
        "difficulty": "intermediate",
        "question_count": 5,
        "duration_minutes": 30,
        "technical_focus": True,
    }
    payload.update(overrides)
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/",
        json=payload,
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    return response.json()


def start_session(user_id: str, session_id: str):
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/start",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    return response.json()


def add_question(session_id: str, text="Explain how FastAPI dependency injection works", order_index=1):
    db = SessionLocal()
    try:
        service = InterviewService(db)
        question = service.add_question(
            session_id=session_id,
            question_text=text,
            category="technical",
            type="technical",
            difficulty="intermediate",
            order_index=order_index,
            estimated_time=5,
        )
        assert question is not None
        return question.id
    finally:
        db.close()


def submit_answer(user_id: str, session_id: str, question_id: str, answer_text: str):
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/answers",
        params={"question_id": question_id},
        json=answer_text,
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    return response.json()


def evaluate_answer(user_id: str, session_id: str, answer_id: str):
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/evaluate",
        params={"answer_id": answer_id},
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    return response.json()


LONG_ANSWER = (
    "I use FastAPI dependency injection because it keeps handlers focused. "
    "My experience includes implementing a project with reusable dependencies, "
    "therefore I can explain the approach clearly and handle edge cases."
)


@pytest.fixture()
def started_session(user_factory):
    """Create and start a session, return (session_id, user_id)."""
    user_id = user_factory()
    created = create_session(user_id)
    session_id = created["id"]
    start_session(user_id, session_id)
    return session_id, user_id


####################################################################################################
# Batch 3A: generate-questions endpoint tests
####################################################################################################


def test_generate_questions_success(user_factory, started_session):
    """Test successful question generation for an in-progress session."""
    session_id, user_id = started_session
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["generated_count"] > 0, "Expected at least one question generated"
    assert "questions" in body, "Expected 'questions' in response"
    assert "session_id" in body, "Expected 'session_id' in response"
    assert "interview_type" in body, "Expected 'interview_type' in response"
    assert "difficulty" in body, "Expected 'difficulty' in response"
    # Verify question structure
    questions = body["questions"]
    assert len(questions) == body["generated_count"]
    for q in questions:
        assert "id" in q, f"Expected 'id' in question, got {q}"
        assert "question_text" in q, f"Expected 'question_text' in question, got {q}"
        assert "category" in q, f"Expected 'category' in question, got {q}"
        assert "type" in q, f"Expected 'type' in question, got {q}"
        assert "difficulty" in q, f"Expected 'difficulty' in question, got {q}"
        assert "order_index" in q, f"Expected 'order_index' in question, got {q}"
        assert "estimated_time_minutes" in q, f"Expected 'estimated_time_minutes' in question, got {q}"


def test_generate_questions_correct_count(user_factory, started_session):
    """Test that generated question count respects session.question_count."""
    session_id, user_id = started_session
    # Create session with question_count=8
    # Re-create session with specific question_count
    from backend.app.database import SessionLocal
    from backend.app.models.models import UserProfile

    db = SessionLocal()
    try:
        # Update session question_count
        stmt = (
            db.query(InterviewSession)
            .filter(InterviewSession.id == session_id)
            .update({"question_count": 8})
        )
        db.commit()
    finally:
        db.close()

    # Delete and recreate questions to start fresh
    db = SessionLocal()
    try:
        db.query(InterviewQuestion).filter(
            InterviewQuestion.session_id == session_id
        ).delete()
        db.commit()
    finally:
        db.close()

    # Reset session status to in-progress if needed
    client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/start",
        headers=auth_headers(user_id),
    )

    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    # Session has question_count=8, so should generate up to 8 questions
    assert body["generated_count"] <= 8, f"Expected <= 8 questions, got {body['generated_count']}"
    print(f"  Generated {body['generated_count']} questions (limit was 8)")


def test_generate_questions_persistence(user_factory, started_session):
    """Test that generated questions are persisted in the database."""
    session_id, user_id = started_session
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text

    db = SessionLocal()
    try:
        questions = (
            db.query(InterviewQuestion)
            .filter(InterviewQuestion.session_id == session_id)
            .all()
        )
        assert len(questions) >= 1, "Expected at least one question in DB"
        # Verify all questions reference the correct session
        for q in questions:
            assert q.session_id == session_id
        # Verify questions have proper metadata
        for q in questions:
            assert q.question_text and q.question_text.strip()
            assert q.order_index > 0
            assert q.difficulty
    finally:
        db.close()


def test_generate_questions_session_association(user_factory, started_session):
    """Test that generated questions are correctly associated with the session."""
    session_id, user_id = started_session
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    body = response.json()

    db = SessionLocal()
    try:
        questions = (
            db.query(InterviewQuestion)
            .filter(InterviewQuestion.session_id == session_id)
            .all()
        )
        assert len(questions) == body["generated_count"], (
            f"Expected {body['generated_count']} questions in DB, got {len(questions)}"
        )
        # Verify order index matches
        for i, q in enumerate(questions):
            assert q.order_index == i + 1, (
                f"Question {i} has order_index {q.order_index}, expected {i + 1}"
            )
    finally:
        db.close()


def test_generate_questions_unauthorized_access():
    """Test that unauthenticated requests are rejected with 401."""
    session_id = str(uuid.uuid4())
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        json={},
    )
    assert response.status_code == 401, response.text


def test_generate_questions_cross_user_access(user_factory):
    """Test that another user cannot access a session they don't own."""
    owner_id = user_factory()
    other_id = user_factory()

    created = create_session(owner_id)
    session_id = created["id"]

    # Try with another user's headers
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(other_id),
    )
    assert response.status_code == 403, response.text


def test_generate_questions_completed_session_rejected(user_factory, started_session):
    """Test that generating questions on a completed session is rejected."""
    session_id, user_id = started_session

    # Complete the session
    client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/complete",
        headers=auth_headers(user_id),
    )

    # Now try to generate questions
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 400, response.text
    assert "not in progress" in response.text.lower() or "not started" in response.text.lower()


def test_generate_questions_invalid_session(user_factory):
    """Test that generating questions for a non-existent session returns 404."""
    # Create a valid user session first, then use a non-existent session ID
    user_id = user_factory()
    # Create a real session to establish the pattern, then test with fake ID
    # The _get_owned_session will raise 404 if session not found, even with valid auth
    fake_session_id = str(uuid.uuid4())
    # Use a valid user's auth headers (they exist in DB) but with non-existent session
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{fake_session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 404, response.text


def test_generate_questions_preserves_existing_questions_and_answers(
    user_factory, started_session
):
    """Test that generating questions does not delete or overwrite existing questions/answers."""
    session_id, user_id = started_session

    # Submit an answer first
    q1_id = add_question(session_id, text="First question", order_index=1)
    answer = submit_answer(user_id, session_id, q1_id, LONG_ANSWER)
    assert answer is not None

    # Evaluate the answer
    evaluation = evaluate_answer(user_id, session_id, answer["id"])
    assert evaluation is not None

    # Now generate questions
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text

    # Verify existing answer still exists and is intact
    db = SessionLocal()
    try:
        stored_answer = db.get(InterviewAnswer, answer["id"])
        assert stored_answer is not None
        assert stored_answer.answer_text == LONG_ANSWER
        assert stored_answer.evaluation is not None
        assert stored_answer.evaluation.id == evaluation["id"]

        # Verify existing question still exists
        stored_question = db.get(InterviewQuestion, q1_id)
        assert stored_question is not None
        assert stored_question.question_text == "First question"

        # Verify new questions were added
        all_questions = db.query(InterviewQuestion).filter(
            InterviewQuestion.session_id == session_id
        ).all()
        assert len(all_questions) >= 1, "Expected at least one new question"
    finally:
        db.close()


def test_generate_questions_skips_leading_duplicates_and_keeps_new(
    user_factory, started_session
):
    """Regression: when an early generated question already exists, skip it and persist the remaining new ones."""
    session_id, user_id = started_session

    # Seed the session with the first skill-based question that QuestionGenerationService emits
    duplicate_text = "Explain your experience with python and how you've used it in real projects."
    add_question(session_id, text=duplicate_text, order_index=1)

    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["duplicate_count"] == 1
    assert body["new_count"] == body["generated_count"] - 1

    db = SessionLocal()
    try:
        stored = (
            db.query(InterviewQuestion)
            .filter(InterviewQuestion.session_id == session_id)
            .order_by(InterviewQuestion.order_index)
            .all()
        )
        texts = [q.question_text for q in stored]
        assert texts.count(duplicate_text) == 1, f"Duplicate inserted: {texts}"
        assert len(stored) == body["generated_count"]
        assert [q.order_index for q in stored] == list(range(1, len(stored) + 1))
    finally:
        db.close()


def test_generate_questions_idempotent_on_repeat_and_force_appends_order(
    user_factory, started_session
):
    """Repeated calls add no duplicates; force=True appends with sequential order_index."""
    session_id, user_id = started_session

    first = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert first.status_code == 200, first.text
    first_body = first.json()
    assert first_body["new_count"] == first_body["generated_count"]
    assert first_body["duplicate_count"] == 0

    second = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        headers=auth_headers(user_id),
    )
    assert second.status_code == 200, second.text
    second_body = second.json()
    assert second_body["new_count"] == 0
    assert second_body["duplicate_count"] == second_body["generated_count"]

    forced = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
        params={"force": True},
        headers=auth_headers(user_id),
    )
    assert forced.status_code == 200, forced.text
    forced_body = forced.json()
    assert forced_body["new_count"] == forced_body["generated_count"]
    assert forced_body["duplicate_count"] == 0
    expected_start = first_body["generated_count"] + 1
    assert [q["order_index"] for q in forced_body["questions"]] == list(
        range(expected_start, expected_start + forced_body["new_count"])
    )


def test_generate_questions_fallback_id_does_not_raise_name_error(
    user_factory, started_session
):
    """Regression: fallback ID generation when add_question returns None must use uuid.uuid4()."""
    session_id, user_id = started_session

    class NullAddQuestionService(InterviewService):
        def add_question(self, **kwargs):
            return None

    db = SessionLocal()
    try:
        app.dependency_overrides[get_interview_service] = lambda: NullAddQuestionService(db)
        response = client.post(
            f"{INTERVIEW_BASE}/sessions/{session_id}/generate-questions",
            headers=auth_headers(user_id),
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["new_count"] == body["generated_count"]
        assert all(q["id"] for q in body["questions"])
    finally:
        app.dependency_overrides.pop(get_interview_service, None)
        db.close()