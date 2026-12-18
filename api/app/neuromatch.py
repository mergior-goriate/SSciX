import re
import unicodedata
from collections.abc import Iterable

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import Field
from sqlalchemy import String, cast, delete, func, or_, select
from sqlalchemy.dialects.postgresql import JSONB, insert

from .auth import DB, Member
from .models import NeuroMatchFeedback, Profile, User
from .schemas import Input, Slug
from .security import limit, require_origin

router = APIRouter(prefix="/intelligence/neuromatch", tags=["SSciX Intelligence"])


def _tokens(values: Iterable[str]) -> set[str]:
    text = " ".join(value for value in values if isinstance(value, str))
    normalized = unicodedata.normalize("NFKD", text.casefold())
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return set(re.findall(r"[^\W_]{2,}", normalized, flags=re.UNICODE))


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def _match(reference: Profile, candidate: Profile) -> dict | None:
    reference_keywords = _tokens(reference.keywords or [])
    candidate_keywords = _tokens(candidate.keywords or [])
    reference_specialization = _tokens([reference.specialization or ""])
    candidate_specialization = _tokens([candidate.specialization or ""])
    reference_interests = _tokens([reference.interests or ""])
    candidate_interests = _tokens([candidate.interests or ""])

    keyword_score = _jaccard(reference_keywords, candidate_keywords)
    specialization_score = _jaccard(reference_specialization, candidate_specialization)
    interests_score = _jaccard(reference_interests, candidate_interests)

    # Explainable baseline; weights are deliberately explicit and versioned.
    score = 0.55 * keyword_score + 0.30 * specialization_score + 0.15 * interests_score
    if score <= 0:
        return None

    common_keywords = sorted(reference_keywords & candidate_keywords)
    common_specialization = sorted(reference_specialization & candidate_specialization)
    common_interests = sorted(reference_interests & candidate_interests)
    reasons = []
    if common_keywords:
        reasons.append("Palavras-chave em comum: " + ", ".join(common_keywords[:8]))
    if common_specialization:
        reasons.append("Especializações relacionadas: " + ", ".join(common_specialization[:8]))
    if common_interests:
        reasons.append("Interesses científicos em comum: " + ", ".join(common_interests[:8]))

    matched_topics = sorted(set(common_keywords + common_specialization + common_interests))
    return {
        "slug": candidate.slug,
        "name": candidate.name,
        "institution": candidate.institution,
        "specialization": candidate.specialization,
        "photo": f"/api/v1/profiles/{candidate.slug}/photo" if candidate.photo else "",
        "score": round(score * 100, 1),
        "matched_topics": matched_topics[:12],
        "reasons": reasons,
    }


@router.get("/recommendations")
def recommendations(
    db: DB,
    user: Member,
    request: Request,
    limit_count: int = Query(default=10, alias="limit", ge=1, le=20),
):
    limit(request, "neuromatch-recommendations", 30, str(user.id))
    reference = db.get(Profile, user.id)
    if reference is None:
        raise HTTPException(404, "Perfil académico indisponível.")

    reference_terms = (
        (reference.keywords or [])
        + [reference.specialization or "", reference.interests or ""]
    )
    tokens = _tokens(reference_terms)
    if not tokens:
        return []

    # Use only public, active and non-hidden profiles. Private profiles and
    # their data are never candidates for recommendations.
    candidate_filters = []
    for token in sorted(tokens)[:20]:
        candidate_filters.extend([
            Profile.specialization.ilike(f"%{token}%"),
            Profile.interests.ilike(f"%{token}%"),
            cast(Profile.keywords, JSONB).has_key(token),
            cast(Profile.keywords, String).ilike(f"%{token}%"),
        ])
    query = (
        select(Profile)
        .join(User, User.id == Profile.user_id)
        .where(
            Profile.user_id != user.id,
            Profile.is_public.is_(True),
            Profile.moderation_hidden.is_(False),
            User.deactivated_at.is_(None),
            User.suspended.is_(False),
            or_(*candidate_filters),
        )
        .order_by(Profile.name, Profile.slug)
        .limit(1000)
    )
    candidates = db.scalars(query).all()
    ranked = []
    for candidate in candidates:
        result = _match(reference, candidate)
        if result is not None:
            ranked.append(result)

    ranked.sort(key=lambda item: (-item["score"], item["name"].casefold(), item["slug"]))
    return ranked[:limit_count]


class NeuroMatchFeedbackInput(Input):
    slug: Slug
    feedback: str = Field(pattern=r"^(relevant|not_relevant)$")


@router.post("/feedback", status_code=204, dependencies=[Depends(require_origin)])
def submit_feedback(data: NeuroMatchFeedbackInput, db: DB, user: Member, request: Request):
    limit(request, "neuromatch-feedback", 30, str(user.id))
    candidate = db.scalar(
        select(Profile)
        .join(User, User.id == Profile.user_id)
        .where(
            Profile.slug == data.slug,
            Profile.is_public.is_(True),
            Profile.moderation_hidden.is_(False),
            User.deactivated_at.is_(None),
            User.suspended.is_(False),
            Profile.user_id != user.id,
        )
    )
    if candidate is None:
        raise HTTPException(404, "Perfil público indisponível.")
    statement = insert(NeuroMatchFeedback).values(
        user_id=user.id, candidate_id=candidate.user_id, feedback=data.feedback
    ).on_conflict_do_update(
        index_elements=[NeuroMatchFeedback.user_id, NeuroMatchFeedback.candidate_id],
        set_={"feedback": data.feedback, "updated_at": func.now()},
    )
    db.execute(statement)
    db.commit()


@router.delete("/feedback/{slug}", status_code=204, dependencies=[Depends(require_origin)])
def delete_feedback(slug: Slug, db: DB, user: Member, request: Request):
    limit(request, "neuromatch-feedback", 30, str(user.id))
    candidate_id = select(Profile.user_id).where(Profile.slug == slug).scalar_subquery()
    db.execute(delete(NeuroMatchFeedback).where(
        NeuroMatchFeedback.user_id == user.id,
        NeuroMatchFeedback.candidate_id == candidate_id,
    ))
    db.commit()
