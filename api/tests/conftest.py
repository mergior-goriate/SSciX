import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config


# Test modules may import app.db during collection. Configure the test database
# before that happens, rather than waiting for the session fixture to execute.
_test_database_url = os.getenv("SSCIX_TEST_DATABASE_URL")
if _test_database_url:
    os.environ["DATABASE_URL"] = _test_database_url


@pytest.fixture(scope="session")
def app_config():
    database = os.getenv("SSCIX_TEST_DATABASE_URL")
    if not database:
        pytest.fail("Defina SSCIX_TEST_DATABASE_URL para uma base de dados de testes PostgreSQL.")
    command.upgrade(Config(str(Path(__file__).parents[1] / "alembic.ini")), "head")
    from app.main import app
    from app.security import APP_ORIGIN

    yield app, APP_ORIGIN
