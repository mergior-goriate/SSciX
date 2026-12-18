from types import SimpleNamespace

import pytest

from app.neuromatch_semantic_provider import (
    MODEL_NAME,
    LocalMultilingualEncoder,
    public_profile_text,
)


class FakeModel:
    def __init__(self):
        self.calls = []

    def encode(self, value, **kwargs):
        self.calls.append((value, kwargs))
        if isinstance(value, list):
            return [[0.6, 0.8] for _ in value]
        return [0.6, 0.8]


def test_public_profile_text_excludes_biography_and_bounds_content():
    profile = SimpleNamespace(
        specialization="Ecologia marinha",
        interests="Conservação costeira",
        keywords=["biodiversidade", "clima"],
        biography="INFORMAÇÃO PRIVADA QUE NÃO DEVE SER ENVIADA",
    )
    result = public_profile_text(profile)
    assert "Ecologia marinha" in result
    assert "biodiversidade" in result
    assert "INFORMAÇÃO PRIVADA" not in result
    assert len(result) <= 2000


def test_encoder_requires_explicit_consent_before_model_use():
    model = FakeModel()
    encoder = LocalMultilingualEncoder(model)
    profile = SimpleNamespace(
        specialization="Ecologia",
        interests="Biodiversidade",
        keywords=["conservação"],
        is_public=True,
        moderation_hidden=False,
    )
    with pytest.raises(PermissionError):
        encoder.encode_profile(profile)
    assert model.calls == []


def test_encoder_generates_normalized_vector_after_consent():
    model = FakeModel()
    encoder = LocalMultilingualEncoder(model)
    profile = SimpleNamespace(
        specialization="Marine ecology",
        interests="Coastal conservation",
        keywords=["biodiversity"],
        is_public=True,
        moderation_hidden=False,
    )
    assert encoder.encode_profile(profile, consented=True) == [0.6, 0.8]
    value, options = model.calls[0]
    assert "Marine ecology" in value
    assert options["normalize_embeddings"] is True
    assert options["convert_to_numpy"] is True


def test_encoder_supports_batch_and_requires_consent():
    model = FakeModel()
    encoder = LocalMultilingualEncoder(model)
    with pytest.raises(PermissionError):
        encoder.encode_texts(["ecology"])
    assert encoder.encode_texts(["ecology", "biodiversity"], consented=True) == [
        [0.6, 0.8], [0.6, 0.8]
    ]


def test_empty_profile_is_rejected():
    encoder = LocalMultilingualEncoder(FakeModel())
    profile = SimpleNamespace(
        is_public=True,
        moderation_hidden=False,
        specialization="",
        interests="",
        keywords=[],
    )
    with pytest.raises(ValueError, match="campos públicos"):
        encoder.encode_profile(profile, consented=True)


def test_model_identifier_is_fixed_and_multilingual():
    assert MODEL_NAME == "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def test_hidden_profile_is_rejected_even_with_consent():
    encoder = LocalMultilingualEncoder(FakeModel())
    profile = SimpleNamespace(
        is_public=True,
        moderation_hidden=True,
        specialization="Ecologia",
        interests="Conservação",
        keywords=["biodiversidade"],
    )
    with pytest.raises(PermissionError, match="moderação"):
        encoder.encode_profile(profile, consented=True)
