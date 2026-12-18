from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

ROOT = "/api/v1"


def test_neuromatch_feedback_requires_auth_and_public_candidate(app_config):
    app, origin = app_config
    from app.db import SessionFactory
    from app.models import NeuroMatchFeedback, Profile, User
    from app.security import PASSWORDS, now

    ids = [uuid4(), uuid4(), uuid4()]
    slugs = [f"nm-feedback-{uid.hex[:12]}" for uid in ids]
    password = "NeuroMatch feedback password"
    with SessionFactory.begin() as db:
        for uid, slug in zip(ids, slugs):
            db.add(User(id=uid, email=f"{slug}@example.com", password_hash=PASSWORDS.hash(password),
                        verified_at=now(), terms_version="local-v1"))
            db.flush()
        db.add(Profile(user_id=ids[0], slug=slugs[0], name="Investigador", is_public=True))
        db.add(Profile(user_id=ids[1], slug=slugs[1], name="Perfil público", is_public=True))
        db.add(Profile(user_id=ids[2], slug=slugs[2], name="Perfil privado", is_public=False))

    try:
        endpoint = f"{ROOT}/intelligence/neuromatch/feedback"
        with TestClient(app, base_url=origin, headers={"Origin": origin}) as client:
            assert client.post(endpoint, json={"slug": slugs[1], "feedback": "relevant"}).status_code == 401
            assert client.post(f"{ROOT}/auth/login", json={
                "email": f"{slugs[0]}@example.com", "password": password,
            }).status_code == 204
            assert client.post(endpoint, json={"slug": slugs[2], "feedback": "relevant"}).status_code == 404
            response = client.post(endpoint, json={"slug": slugs[1], "feedback": "relevant"})
            assert response.status_code == 204, response.text
            response = client.post(endpoint, json={"slug": slugs[1], "feedback": "not_relevant"})
            assert response.status_code == 204, response.text
            with SessionFactory() as db:
                rows = db.scalars(select(NeuroMatchFeedback).where(
                    NeuroMatchFeedback.user_id == ids[0],
                    NeuroMatchFeedback.candidate_id == ids[1],
                )).all()
                assert len(rows) == 1
                assert rows[0].feedback == "not_relevant"
            assert client.delete(f"{endpoint}/{slugs[1]}").status_code == 204
            with SessionFactory() as db:
                assert db.scalar(select(NeuroMatchFeedback).where(
                    NeuroMatchFeedback.user_id == ids[0],
                    NeuroMatchFeedback.candidate_id == ids[1],
                )) is None
    finally:
        with SessionFactory.begin() as db:
            db.execute(delete(User).where(User.id.in_(ids)))
