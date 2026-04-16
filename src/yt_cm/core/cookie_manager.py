"""YouTube Cookie Manager - Core domain logic."""

import http.cookiejar
import time
from pathlib import Path
from typing import Any

from yt_cm.core.http_client import HttpClient


class YouTubeCookieManager:
    """Manages YouTube cookies in Netscape format.

    Handles cookie validation, session renewal, and authentication info extraction.

    Attributes:
        cookie_file: Path to the Netscape-format cookie file.

    Example:
        >>> manager = YouTubeCookieManager("cookies.txt")
        >>> result = manager.validate()
        >>> print(result["valid"])
        True
    """

    YOUTUBE_URLS = {
        "base": "https://www.youtube.com",
        "si": "https://www.youtube.com/signin?next=%2F",
        "browse": "https://www.youtube.com/youtubei/v1/browse",
        "account": "https://accounts.google.com",
    }

    def __init__(self, cookie_file: str) -> None:
        """Initialize the cookie manager.

        Args:
            cookie_file: Path to Netscape-format cookie file.

        Raises:
            FileNotFoundError: If cookie file does not exist.
        """
        self.cookie_file = Path(cookie_file)
        self.cookies: dict[str, dict[str, Any]] = {}
        self._http_client = HttpClient()
        self._load_cookies()

    def reload_cookies(self) -> None:
        """Reload cookies from the cookie file.

        Call this method when the cookie file has been updated externally.
        """
        self._load_cookies()

    def _load_cookies(self) -> None:
        """Load cookies from the Netscape-format file.

        Raises:
            FileNotFoundError: If cookie file does not exist.
        """
        if not self.cookie_file.exists():
            raise FileNotFoundError(f"Cookie file not found: {self.cookie_file}")

        jar = http.cookiejar.MozillaCookieJar(self.cookie_file)
        jar.load(ignore_discard=True, ignore_expires=True)

        self.cookies = {}
        for cookie in jar:
            self.cookies[cookie.name] = {
                "value": cookie.value,
                "domain": cookie.domain,
                "path": cookie.path,
                "expires": cookie.expires,
                "secure": cookie.secure,
            }

    def _get_cookie_header(self) -> str:
        """Build the Cookie header string from loaded cookies.

        Returns:
            Cookie header string in format "name1=value1; name2=value2".
        """
        return "; ".join(f"{k}={v['value']}" for k, v in self.cookies.items())

    def validate(self) -> dict[str, Any]:
        """Validate cookie by making an authenticated request to YouTube.

        Returns:
            Dictionary with:
                - valid (bool): Whether cookie is valid
                - message (str): Description of result
                - cookies (list[str]): List of cookie names
        """
        result = self._http_client.get(
            self.YOUTUBE_URLS["base"],
            cookie_header=self._get_cookie_header(),
        )

        if result is None or "error" in result:
            return {
                "valid": False,
                "message": result.get("error", "Request failed")
                if result
                else "Request failed",
                "cookies": list(self.cookies.keys()),
            }

        content = result.get("text", "")
        if "Sign in" in content and "google" in content.lower():
            return {
                "valid": False,
                "message": "Not logged in - redirected to sign in page",
                "cookies": list(self.cookies.keys()),
            }

        return {
            "valid": True,
            "message": "Cookie is valid - session active",
            "cookies": list(self.cookies.keys()),
        }

    def renew_session(self) -> dict[str, Any]:
        """Validate and refresh the YouTube session.

        Returns:
            Dictionary with:
                - renewed (bool): Whether session was refreshed
                - message (str): Description of result
                - timestamp (float): Current timestamp
                - cookies (list[str]): List of cookie names
                - cookie_expiry (dict): Expiration info for each cookie
        """
        result = self.validate()

        if not result["valid"]:
            return {
                "renewed": False,
                "message": "Cannot renew: cookie is invalid or expired. Please obtain a new cookie.",
                "original_status": result,
            }

        renew_result = self._http_client.get(
            self.YOUTUBE_URLS["base"],
            cookie_header=self._get_cookie_header(),
        )

        cookie_expiry: dict[str, dict[str, Any]] = {}
        for name, cookie in self.cookies.items():
            if cookie["expires"]:
                expiry_date = time.strftime(
                    "%Y-%m-%d %H:%M:%S", time.gmtime(cookie["expires"])
                )
                cookie_expiry[name] = {
                    "expires_timestamp": cookie["expires"],
                    "expires_date_utc": expiry_date,
                    "expired": cookie["expires"] < time.time(),
                }

        if renew_result and "error" not in renew_result:
            return {
                "renewed": True,
                "message": "Session refreshed successfully - cookie is valid",
                "timestamp": time.time(),
                "cookies": list(self.cookies.keys()),
                "cookie_expiry": cookie_expiry,
            }

        error_msg = (
            renew_result.get("error") if renew_result else "Unknown error"
        ) or "Failed to refresh session"
        return {
            "renewed": False,
            "message": error_msg,
            "timestamp": time.time(),
        }

    def get_auth_info(self) -> dict[str, Any]:
        """Get authentication cookie information.

        Checks for presence of essential auth cookies (SID, HSID, etc.)
        and their expiration status.

        Returns:
            Dictionary with:
                - all_present (bool): All auth cookies present
                - missing_cookies (list[str]): Missing cookie names
                - cookies (dict): Per-cookie info
                - sid_auth (bool): SID-type cookie present
        """
        required_cookies = [
            ("SID", ["SID", "__Secure-1PSID", "__Secure-3PSID"]),
            ("HSID", ["HSID", "__Secure-1PSID"]),
            ("SSID", ["SSID", "__Secure-1PSID"]),
            ("APISID", ["APISID", "__Secure-3PAPISID"]),
            ("SAPISID", ["SAPISID", "__Secure-3PAPISID"]),
            ("LOGIN_INFO", ["LOGIN_INFO", "__Secure-1PLOGIN_INFO"]),
        ]

        found: dict[str, dict[str, Any]] = {}
        missing: list[str] = []
        sid_auth = False

        for canonical, names in required_cookies:
            present = False
            expires: float | None = None
            expired: bool | None = None

            for name in names:
                if name in self.cookies:
                    present = True
                    cookie = self.cookies[name]
                    expires = cookie["expires"]
                    expired = (
                        cookie["expires"] < time.time() if cookie["expires"] else None
                    )
                    if canonical == "SID":
                        sid_auth = True
                    break

            found[canonical] = {
                "present": present,
                "expires": expires,
                "expired": expired,
            }
            if not present:
                missing.append(canonical)

        return {
            "all_present": len(missing) == 0,
            "missing_cookies": missing,
            "cookies": found,
            "sid_auth": sid_auth,
        }

    def export_netscape(self, output_file: str | None = None) -> str:
        """Export cookies back to Netscape format.

        Args:
            output_file: Optional path to write cookies. If None, returns string.

        Returns:
            Netscape-format cookie file content.
        """
        output = output_file or str(self.cookie_file)
        lines = ["# Netscape HTTP Cookie File"]

        for name, cookie in self.cookies.items():
            domain = cookie["domain"]
            flag = "TRUE" if domain.startswith(".") else "FALSE"
            path = cookie["path"]
            secure = "TRUE" if cookie["secure"] else "FALSE"
            expires = cookie["expires"] or 0
            value = cookie["value"]

            lines.append(
                f"{domain}\t{flag}\t{path}\t{secure}\t{expires}\t{name}\t{value}"
            )

        content = "\n".join(lines) + "\n"

        if output_file:
            Path(output).write_text(content)

        return content

    def get_earliest_expiry(self) -> float | None:
        """Get the earliest cookie expiration timestamp.

        Returns:
            Unix timestamp of earliest expiration, or None if no expirations set.
        """
        expirations = [c["expires"] for c in self.cookies.values() if c["expires"]]
        return min(expirations) if expirations else None
