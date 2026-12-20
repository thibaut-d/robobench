"""Keep simultaneous local physics qualifications from duplicating native resources."""

from collections.abc import Iterator

import pytest

from robobench.film_io import reserve


@pytest.fixture(scope="session", autouse=True)
def physics_session(request: pytest.FixtureRequest) -> Iterator[None]:
    if any(item.get_closest_marker("mujoco") for item in request.session.items):
        with reserve("pytest-mujoco"):
            yield
    else:
        yield
