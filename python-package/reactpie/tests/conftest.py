from reactpie import ReactContext, ReactRouter

_test_ctx = ReactContext()
_test_router = _test_ctx.create_router("test")

import pytest


@pytest.fixture
def ctx():
    return _test_ctx


@pytest.fixture
def router():
    return _test_router


@pytest.fixture
def captured_deltas():
    deltas = []
    original = _test_router.push_delta
    _test_router.push_delta = lambda d: deltas.append(d)
    yield deltas
    _test_router.push_delta = original
