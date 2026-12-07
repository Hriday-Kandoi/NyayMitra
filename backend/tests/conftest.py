import pytest

from backend.core import rate_limit


@pytest.fixture(autouse=True)
def reset_rate_limits():
    for limit in (rate_limit.CHAT_LIMIT, rate_limit.DOCUMENT_LIMIT, rate_limit.PRECEDENT_LIMIT):
        limit.reset()
    yield
