"""Regression tests for Batch 2A interview API security and correctness."""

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
from backend.app.models.interview_models import (
    InterviewAnswer,
    InterviewEvaluation,
    InterviewPreparationPlan,
    InterviewQuestion,
    InterviewSession,
)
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
                email=f"interview-{uuid.uuid4().hex}@example.com",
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

    yield make_user

    db = SessionLocal()
    try:
        for user_id in created_ids:
            user = db.get(UserProfile, user_id)
            if user is not None:
                db.delete(user)
        db.commit()
    finally:
        db.close()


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


def start_session(user_id: str, session_id: str):
    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/start",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    return response.json()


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


def prepare_started_session(user_id: str):
    created = create_session(user_id)
    session_id = created["id"]
    start_session(user_id, session_id)
    question_id = add_question(session_id)
    return session_id, question_id


LONG_ANSWER = (
    "I use FastAPI dependency injection because it keeps handlers focused. "
    "My experience includes implementing a project with reusable dependencies, "
    "therefore I can explain the approach clearly and handle edge cases."
)


def test_unauthenticated_interview_routes_return_401():
    session_id = "00000000-0000-0000-0000-000000000000"
    requests = [
        ("post", f"{INTERVIEW_BASE}/sessions/", {"json": {}}),
        ("get", f"{INTERVIEW_BASE}/sessions/", {}),
        ("get", f"{INTERVIEW_BASE}/sessions/{session_id}", {}),
        ("post", f"{INTERVIEW_BASE}/sessions/{session_id}/start", {}),
        ("post", f"{INTERVIEW_BASE}/sessions/{session_id}/questions", {}),
        (
            "post",
            f"{INTERVIEW_BASE}/sessions/{session_id}/answers",
            {"params": {"question_id": "q-1"}, "json": "answer"},
        ),
        (
            "post",
            f"{INTERVIEW_BASE}/sessions/{session_id}/evaluate",
            {"params": {"answer_id": "a-1"}},
        ),
        ("post", f"{INTERVIEW_BASE}/sessions/{session_id}/complete", {}),
        ("get", f"{INTERVIEW_BASE}/sessions/{session_id}/analytics", {}),
        ("get", f"{INTERVIEW_BASE}/sessions/{session_id}/preparation-plan", {}),
    ]
    for method, url, kwargs in requests:
        response = getattr(client, method)(url, **kwargs)
        assert response.status_code == 401, (method, url, response.status_code, response.text)


def test_authenticated_user_can_create_list_and_get_own_session(user_factory):
    owner_id = user_factory()
    other_id = user_factory()
    headers = auth_headers(owner_id)

    created = client.post(
        f"{INTERVIEW_BASE}/sessions/",
        json={
            "user_profile_id": other_id,  # must be ignored; identity comes from JWT
            "title": "Own Session",
            "interview_type": "behavioral",
            "question_count": 5,
        },
        headers=headers,
    )
    assert created.status_code == 200, created.text
    session_id = created.json()["id"]

    db = SessionLocal()
    try:
        db_session = db.get(InterviewSession, session_id)
        assert db_session is not None
        assert db_session.user_profile_id == owner_id
        assert db_session.title == "Own Session"
    finally:
        db.close()

    listed = client.get(f"{INTERVIEW_BASE}/sessions/", headers=headers)
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()["sessions"]] == [session_id]

    detail = client.get(f"{INTERVIEW_BASE}/sessions/{session_id}", headers=headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["id"] == session_id
    assert detail.json()["questions"] == []
    assert detail.json()["answer_count"] == 0

    other_list = client.get(f"{INTERVIEW_BASE}/sessions/", headers=auth_headers(other_id))
    assert other_list.status_code == 200
    assert other_list.json()["sessions"] == []


def test_user_cannot_access_another_users_session(user_factory):
    owner_id = user_factory()
    other_id = user_factory()
    session_id, question_id = prepare_started_session(owner_id)
    answer = submit_answer(owner_id, session_id, question_id, LONG_ANSWER)
    other_headers = auth_headers(other_id)

    checks = [
        ("get", f"{INTERVIEW_BASE}/sessions/{session_id}", {}),
        ("post", f"{INTERVIEW_BASE}/sessions/{session_id}/start", {}),
        ("post", f"{INTERVIEW_BASE}/sessions/{session_id}/questions", {}),
        (
            "post",
            f"{INTERVIEW_BASE}/sessions/{session_id}/answers",
            {"params": {"question_id": question_id}, "json": LONG_ANSWER},
        ),
        (
            "post",
            f"{INTERVIEW_BASE}/sessions/{session_id}/evaluate",
            {"params": {"answer_id": answer["id"]}},
        ),
        ("post", f"{INTERVIEW_BASE}/sessions/{session_id}/complete", {}),
        ("get", f"{INTERVIEW_BASE}/sessions/{session_id}/analytics", {}),
        ("get", f"{INTERVIEW_BASE}/sessions/{session_id}/preparation-plan", {}),
    ]
    for method, url, kwargs in checks:
        response = getattr(client, method)(url, headers=other_headers, **kwargs)
        assert response.status_code == 403, (method, url, response.status_code, response.text)

    missing = client.get(
        f"{INTERVIEW_BASE}/sessions/{uuid.uuid4()}",
        headers=other_headers,
    )
    assert missing.status_code == 404

    db = SessionLocal()
    try:
        assert db.get(InterviewSession, session_id).status == "in-progress"
        assert db.get(InterviewAnswer, answer["id"]) is not None
    finally:
        db.close()


def test_services_are_request_scoped(user_factory):
    user_id = user_factory()
    db1 = SessionLocal()
    db2 = SessionLocal()
    db3 = SessionLocal()
    try:
        service1 = get_interview_service(db1)
        service2 = get_interview_service(db2)
        assert isinstance(service1, InterviewService)
        assert isinstance(service2, InterviewService)
        assert service1 is not service2
        assert service1.db is db1
        assert service2.db is db2

        eval1 = get_evaluation_service()
        eval2 = get_evaluation_service()
        assert isinstance(eval1, AnswerEvaluationService)
        assert eval1 is not eval2

        profile = db3.get(UserProfile, user_id)
        question1 = get_question_service(profile, db1)
        question2 = get_question_service(profile, db2)
        assert question1 is not question2
    finally:
        db1.close()
        db2.close()
        db3.close()


def test_question_id_queries_return_actual_ids(user_factory):
    user_id = user_factory()
    created = create_session(user_id)
    session_id = created["id"]
    q1 = add_question(session_id, text="Question one", order_index=1)
    q2 = add_question(session_id, text="Question two", order_index=2)

    db = SessionLocal()
    try:
        service = InterviewService(db)
        assert set(service._get_question_ids(session_id)) == {q1, q2}
        session = db.get(InterviewSession, session_id)
        assert set(service._get_question_ids_from_session([session])) == {q1, q2}
        assert set(service._get_question_ids_from_session([session_id])) == {q1, q2}
        assert service._get_question_ids_from_session([]) == []
    finally:
        db.close()


def test_answer_submission_works_and_next_question_status(user_factory):
    user_id = user_factory()
    session_id, question_id = prepare_started_session(user_id)
    headers = auth_headers(user_id)

    next_question = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/questions",
        params={"current_order": 0},
        headers=headers,
    )
    assert next_question.status_code == 200, next_question.text
    assert next_question.json()["question"]["id"] == question_id
    assert next_question.json()["session_status"] == "in-progress"

    answer = submit_answer(user_id, session_id, question_id, LONG_ANSWER)
    assert answer["question_id"] == question_id
    assert answer["id"]
    assert answer["answer_text"].endswith("...")
    assert len(answer["answer_text"]) == 103

    duplicate = submit_answer(user_id, session_id, question_id, "Second answer")
    assert duplicate["id"] == answer["id"]

    detail = client.get(f"{INTERVIEW_BASE}/sessions/{session_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["answer_count"] == 1

    db = SessionLocal()
    try:
        stored = db.get(InterviewAnswer, answer["id"])
        assert stored is not None
        assert stored.user_profile_id == user_id
        assert stored.answer_text == LONG_ANSWER
    finally:
        db.close()


def test_evaluate_answer_persists_and_reuses_evaluation_row(user_factory):
    user_id = user_factory()
    session_id, question_id = prepare_started_session(user_id)
    answer = submit_answer(user_id, session_id, question_id, LONG_ANSWER)

    first = evaluate_answer(user_id, session_id, answer["id"])
    assert first["answer_id"] == answer["id"]
    assert first["id"]
    assert 0.0 <= first["overall_score"] <= 1.0
    assert first["overall_percentage"] == round(first["overall_score"] * 100, 1)
    assert isinstance(first["criterion_scores"], dict)
    assert "technical_correctness" in first["criterion_scores"]
    assert "communication quality" in first["criterion_scores"]
    assert isinstance(first["strengths"], list)
    assert isinstance(first["weaknesses"], list)
    assert isinstance(first["suggested_improvements"], list)
    assert first["evaluated_at"]

    db = SessionLocal()
    try:
        stored_answer = db.get(InterviewAnswer, answer["id"])
        evaluation = stored_answer.evaluation
        assert evaluation is not None
        assert evaluation.id == first["id"]
        assert evaluation.answer_id == answer["id"]
        assert evaluation.overall_score == first["overall_score"]
        for column in (
            "technical_score",
            "conceptual_score",
            "relevance_score",
            "completeness_score",
            "clarity_score",
            "problem_solving_score",
            "communication_score",
        ):
            value = getattr(evaluation, column)
            assert value is not None
            assert 0.0 <= value <= 1.0
        assert evaluation.strengths
        assert evaluation.weaknesses
        assert evaluation.suggested_improvement
        assert evaluation.example_improved_answer
        evaluation_count = (
            db.query(InterviewEvaluation)
            .filter(InterviewEvaluation.answer_id == answer["id"])
            .count()
        )
        assert evaluation_count == 1
    finally:
        db.close()

    second = evaluate_answer(user_id, session_id, answer["id"])
    assert second["id"] == first["id"]

    db = SessionLocal()
    try:
        assert (
            db.query(InterviewEvaluation)
            .filter(InterviewEvaluation.answer_id == answer["id"])
            .count()
            == 1
        )
    finally:
        db.close()


def test_failed_evaluation_does_not_corrupt_existing_answer(user_factory):
    user_id = user_factory()
    session_id, question_id = prepare_started_session(user_id)
    answer = submit_answer(user_id, session_id, question_id, LONG_ANSWER)
    existing = evaluate_answer(user_id, session_id, answer["id"])

    class BrokenEvaluationService:
        def evaluate(self, **kwargs):
            raise RuntimeError("simulated evaluation failure")

    app.dependency_overrides[get_evaluation_service] = lambda: BrokenEvaluationService()
    try:
        response = client.post(
            f"{INTERVIEW_BASE}/sessions/{session_id}/evaluate",
            params={"answer_id": answer["id"]},
            headers=auth_headers(user_id),
        )
        assert response.status_code == 500
        assert response.json()["detail"] == "Evaluation failed"
    finally:
        app.dependency_overrides.pop(get_evaluation_service, None)

    db = SessionLocal()
    try:
        stored_answer = db.get(InterviewAnswer, answer["id"])
        assert stored_answer is not None
        assert stored_answer.answer_text == LONG_ANSWER
        assert stored_answer.evaluation is not None
        assert stored_answer.evaluation.id == existing["id"]
    finally:
        db.close()


def test_complete_session_marks_completed_and_generates_plan(user_factory):
    user_id = user_factory()
    session_id, question_id = prepare_started_session(user_id)
    answer = submit_answer(user_id, session_id, question_id, LONG_ANSWER)
    evaluate_answer(user_id, session_id, answer["id"])

    response = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/complete",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == session_id
    assert body["status"] == "completed"
    assert body["completed_at"]
    assert body["preparation_plan_generated"] is True
    assert body["plan_id"]
    assert body["answer_count"] == 1

    db = SessionLocal()
    try:
        stored_session = db.get(InterviewSession, session_id)
        assert stored_session.status == "completed"
        assert stored_session.completed_at is not None
        plan = db.get(InterviewPreparationPlan, body["plan_id"])
        assert plan is not None
        assert plan.user_profile_id == user_id
        assert plan.weak_areas
    finally:
        db.close()


def test_analytics_works_with_and_without_answers(user_factory):
    user_id = user_factory()
    session_id, question_id = prepare_started_session(user_id)
    answer = submit_answer(user_id, session_id, question_id, LONG_ANSWER)
    evaluation = evaluate_answer(user_id, session_id, answer["id"])

    response = client.get(
        f"{INTERVIEW_BASE}/sessions/{session_id}/analytics",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["session_id"] == session_id
    assert body["overall_average_score"] == round(evaluation["overall_score"], 2)
    assert body["overall_average_percentage"] == round(evaluation["overall_score"] * 100, 1)
    assert body["category_averages"]["technical"] == round(
        evaluation["criterion_scores"]["technical_correctness"]["score"], 2
    )
    assert body["category_averages"]["practical"] == 0.5
    assert body["recommendations"]
    assert body["sessions_completed"] == 0

    empty_session = create_session(user_id)
    empty_response = client.get(
        f"{INTERVIEW_BASE}/sessions/{empty_session['id']}/analytics",
        headers=auth_headers(user_id),
    )
    assert empty_response.status_code == 200, empty_response.text
    empty_body = empty_response.json()
    assert empty_body["overall_average_score"] == 0.5
    assert empty_body["recommendations"]


def test_preparation_plan_returns_parsed_lists(user_factory):
    user_id = user_factory()
    session_id, question_id = prepare_started_session(user_id)
    answer = submit_answer(user_id, session_id, question_id, LONG_ANSWER)
    evaluation = evaluate_answer(user_id, session_id, answer["id"])
    complete = client.post(
        f"{INTERVIEW_BASE}/sessions/{session_id}/complete",
        headers=auth_headers(user_id),
    )
    assert complete.status_code == 200, complete.text

    response = client.get(
        f"{INTERVIEW_BASE}/sessions/{session_id}/preparation-plan",
        headers=auth_headers(user_id),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"]
    assert isinstance(body["weak_areas"], list)
    assert isinstance(body["priority_topics"], list)
    assert isinstance(body["practice_questions"], list)
    assert isinstance(body["suggested_projects"], list)
    assert isinstance(body["daily_goals"], list)
    assert body["daily_goals"]
    assert all(weakness in body["weak_areas"] for weakness in evaluation["weaknesses"])
