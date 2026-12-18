"""Opt-in local multilingual embedding adapter for public researcher profiles.

No model is loaded at import time. The encoder only accepts explicit consent
and uses public profile fields; biography, messages and activity are excluded.
"""
from collections.abc import Sequence
from math import isfinite
from typing import Any

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MAX_PROFILE_TEXT_LENGTH = 2000


def public_profile_text(profile: Any) -> str:
    """Build bounded model input from public discovery fields only."""
    keywords = getattr(profile, "keywords", None) or []
    if not isinstance(keywords, (list, tuple)):
        keywords = []
    fields = [
        str(getattr(profile, "specialization", "") or ""),
        str(getattr(profile, "interests", "") or ""),
        " ".join(str(item) for item in keywords if isinstance(item, str)),
    ]
    return " ".join(part.strip() for part in fields if part.strip())[:MAX_PROFILE_TEXT_LENGTH]


class LocalMultilingualEncoder:
    """Lazy local SentenceTransformers adapter; never calls a remote API."""

    def __init__(self, model: Any | None = None):
        self._model = model

    def _get_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError:
                raise RuntimeError(
                    "O motor semântico opcional requer sentence-transformers."
                ) from None
            self._model = SentenceTransformer(MODEL_NAME, device="cpu")
        return self._model

    def encode_profile(self, profile: Any, *, consented: bool = False) -> list[float]:
        if getattr(profile, "is_public", False) is not True:
            raise PermissionError("Só é permitido gerar embeddings de perfis públicos.")
        if getattr(profile, "moderation_hidden", False) is True:
            raise PermissionError("Perfis ocultados pela moderação não podem ser indexados.")
        if consented is not True:
            raise PermissionError("É necessário consentimento explícito para gerar embeddings.")
        text = public_profile_text(profile)
        if not text:
            raise ValueError("O perfil não contém campos públicos suficientes para análise semântica.")
        vector = self._get_model().encode(
            text,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        values = [float(value) for value in vector]
        if not values or any(not isfinite(value) for value in values):
            raise ValueError("O modelo devolveu um embedding inválido.")
        return values

    def encode_texts(self, texts: Sequence[str], *, consented: bool = False) -> list[list[float]]:
        if consented is not True:
            raise PermissionError("É necessário consentimento explícito para gerar embeddings.")
        if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("Forneça textos não vazios.")
        bounded = [text.strip()[:MAX_PROFILE_TEXT_LENGTH] for text in texts]
        vectors = self._get_model().encode(
            bounded,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        result = []
        for vector in vectors:
            values = [float(value) for value in vector]
            if not values or any(not __import__("math").isfinite(value) for value in values):
                raise ValueError("O modelo devolveu um embedding inválido.")
            result.append(values)
        return result
