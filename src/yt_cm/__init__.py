"""yt_cm - YouTube Cookie Manager."""

__version__ = "0.1.0"

__all__ = [
    "YouTubeCookieManager",
    "CookieDaemon",
]

from yt_cm.core import YouTubeCookieManager
from yt_cm.services import CookieDaemon
