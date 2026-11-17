from __future__ import annotations

import pytest

from ogk_server.config import DEFAULT_SECRET_KEY
from ogk_server.main import create_app

from .conftest import make_settings


def test_running_for_real_with_the_default_secret_key_is_refused():
    with pytest.raises(RuntimeError, match="OGK_SECRET_KEY"):
        create_app(make_settings(dev_mode=False, secret_key=DEFAULT_SECRET_KEY))


def test_dev_mode_may_use_the_default_secret_key():
    create_app(make_settings(dev_mode=True, secret_key=DEFAULT_SECRET_KEY))


def test_a_private_secret_key_is_accepted_in_production():
    create_app(make_settings(dev_mode=False, secret_key="khoa-rieng-cua-toi-khoa-rieng-0123456789"))
