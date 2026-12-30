"""One-time codes for signing in."""

import re

from lykke.core.utils.login_codes import generate_login_code, hash_login_code


def test_codes_are_easy_to_type_and_never_the_same():
    codes = {generate_login_code() for _ in range(1000)}

    assert len(codes) == 1000
    for code in codes:
        assert re.fullmatch(r"[2-9a-z]{4}-[2-9a-z]{4}", code)
        assert not set("iloou") & set(code)


def test_how_a_code_is_typed_does_not_matter():
    expected = hash_login_code("k7m2-p9xd")

    for typed in ("K7M2-P9XD", "k7m2p9xd", " k7m2 p9xd ", "k7m2\N{EN DASH}p9xd"):
        assert hash_login_code(typed) == expected
    assert hash_login_code("k7m2-p9xe") != expected
