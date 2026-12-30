"""The link behind a login code, for a phone's camera."""

from ipaddress import ip_address
from urllib.parse import urlsplit

import segno

from lykke.core.config import app_config


def _is_this_machine_only(host: str) -> bool:
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def get_login_link(code: str) -> str | None:
    """Get a link that fills the code in, or None if other devices can't open Lykke."""
    if _is_this_machine_only(urlsplit(app_config.WEB_DOMAIN).hostname or "localhost"):
        return None
    # Browsers don't send what's after the #, so the code stays out of logs.
    return f"{app_config.WEB_DOMAIN.rstrip('/')}/login#code={code}"


def make_qr_code(link: str) -> segno.QRCode:
    """Turn a link into a QR code."""
    return segno.make_qr(link)
