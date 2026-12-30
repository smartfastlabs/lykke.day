"""The link that a QR code opens."""

import pytest

from lykke.core.config import app_config
from lykke.presentation.login_link import get_login_link


@pytest.mark.parametrize(
    ("address", "link"),
    [
        ("https://lykke.example", "https://lykke.example/login#code=k7m2-p9xd"),
        ("https://lykke.example/", "https://lykke.example/login#code=k7m2-p9xd"),
        ("http://192.168.1.5:8888", "http://192.168.1.5:8888/login#code=k7m2-p9xd"),
        ("http://localhost:8888", None),
        ("http://127.0.0.1:8888", None),
        ("http://[::1]:8888", None),
        ("", None),
    ],
)
def test_links_only_to_addresses_that_other_devices_can_open(
    monkeypatch, address, link
):
    monkeypatch.setitem(vars(app_config), "WEB_DOMAIN", address)

    assert get_login_link("k7m2-p9xd") == link
