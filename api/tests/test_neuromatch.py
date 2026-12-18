from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete

ROOT = "/api/v1"


def test_neuromatch_recommends_only_public_profiles_with_explanations(app_config):
    app, origin = app_config
    from app.db import SessionFactory
    from app.models import Profile, User
    from app.security import PASSWORDS, now

    ids = [uuid4(), uuid4(), uuid4(), uuid4()]
    slugs = [f"neuromatch-{uid.hex[:12]}" for uid in ids]
    password = "NeuroMatch test password"
    with SessionFactory.begin() as db:
        for uid, slug in zip(ids, slugs):
            db.add(User(id=uid, email=f"{slug}@example.com", password_hash=PASSWORDS.hash(password),
                        verified_at=now(), terms_version="local-v1"))
            db.flush()
        db.add(Profile(user_id=ids[0], slug=slugs[0], name="Investigador de referência",
                       keywords=["biodiversidade marinha", "ecologia"], specialization="Ecologia marinha",
                       interests="conservação costeira", is_public=False))
        db.add(Profile(user_id=ids[1], slug=slugs[1], name="Investigadora compatível",
                       keywords=["biodiversidade marinha", "ecologia"], specialization="Oceanografia",
                       interests="modelação climática", is_public=True))
        db.add(Profile(user_id=ids[2], slug=slugs[2], name="Perfil privado",
                       keywords=["biodiversidade marinha"], specialization="Ecologia marinha",
                       interests="conservação costeira", is_public=False))
        db.add(Profile(user_id=ids[3], slug=slugs[3], name="Perfil sem afinidade",
                       keywords=["matemática pura"], specialization="Álgebra", interests="Topologia",
                       is_public=True))

    try:
        with TestClient(app, base_url=origin, headers={"Origin": origin}) as client:
            for slug in slugs[:1]:
                assert client.post(f"{ROOT}/auth/login", json={
                    "email": f"{slug}@example.com", "password": password,
                }).status_code == 204
            endpoint = f"{ROOT}/intelligence/neuromatch/recommendations"
            with TestClient(app, base_url=origin) as anonymous:
                assert anonymous.get(endpoint).status_code == 401
            response = client.get(endpoint)
            assert response.status_code == 200, response.text
            matches = response.json()
            assert [item["slug"] for item in matches] == [slugs[1]]
            assert matches[0]["score"] == 55.0
            assert "biodiversidade" in matches[0]["matched_topics"]
            assert matches[0]["reasons"]
            assert client.get(f"{ROOT}/intelligence/neuromatch/recommendations?limit=0").status_code == 422
    finally:
        with SessionFactory.begin() as db:
            db.execute(delete(User).where(User.id.in_(ids)))
