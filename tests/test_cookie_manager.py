"""Tests for YouTubeCookieManager."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from yt_cm.core import YouTubeCookieManager


class TestCookieManagerInit:
    """Tests for YouTubeCookieManager initialization."""

    def test_loads_valid_cookie_file(self, sample_cookie_file: str) -> None:
        """Test loading a valid Netscape-format cookie file."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        assert len(manager.cookies) == 4
        assert "SID" in manager.cookies
        assert "__Secure-3PSID" in manager.cookies

    def test_raises_on_nonexistent_file(self, nonexistent_file: str) -> None:
        """Test that FileNotFoundError is raised for missing file."""
        with pytest.raises(FileNotFoundError):
            YouTubeCookieManager(str(nonexistent_file))

    def test_handles_secure_prefix_cookies(self, sample_cookie_file: str) -> None:
        """Test handling of __Secure- prefixed cookies."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        secure_cookies = [
            k for k in manager.cookies.keys() if k.startswith("__Secure-")
        ]
        assert len(secure_cookies) >= 2


class TestCookieManagerReload:
    """Tests for cookie reload functionality."""

    def test_reload_refreshes_cookies(self, sample_cookie_file: str) -> None:
        """Test that reload_cookies refreshes the cookie cache."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        initial_count = len(manager.cookies)
        assert initial_count == 4

        manager.reload_cookies()
        assert len(manager.cookies) == initial_count


class TestCookieHeader:
    """Tests for cookie header generation."""

    def test_generates_correct_header_format(self, sample_cookie_file: str) -> None:
        """Test that cookie header is in correct format."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        header = manager._get_cookie_header()

        assert "SID=test_sid_value" in header
        assert "__Secure-3PSID=test_secure_psid" in header
        assert "; " in header


class TestAuthInfo:
    """Tests for authentication info extraction."""

    def test_detects_present_sid_cookies(self, sample_cookie_file: str) -> None:
        """Test detection of SID-type cookies."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        result = manager.get_auth_info()

        assert result["sid_auth"] is True
        assert "SID" in result["cookies"]

    def test_detects_missing_cookies(self, minimal_cookie_file: str) -> None:
        """Test detection of missing authentication cookies."""
        manager = YouTubeCookieManager(str(minimal_cookie_file))
        result = manager.get_auth_info()

        assert result["all_present"] is False
        assert "HSID" in result["missing_cookies"]
        assert "SSID" in result["missing_cookies"]
        assert "LOGIN_INFO" in result["missing_cookies"]

    def test_shows_expiry_info(self, sample_cookie_file: str) -> None:
        """Test that expiry information is included."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        result = manager.get_auth_info()

        assert result["cookies"]["SID"]["expires"] is not None
        assert result["cookies"]["SID"]["expires"] > 0

    def test_identifies_expired_cookies(self, expired_cookie_file: str) -> None:
        """Test identification of expired cookies."""
        manager = YouTubeCookieManager(str(expired_cookie_file))
        result = manager.get_auth_info()

        assert result["cookies"]["SID"]["expired"] is True


class TestExport:
    """Tests for Netscape format export."""

    def test_export_generates_netscape_format(self, sample_cookie_file: str) -> None:
        """Test export produces valid Netscape format."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        content = manager.export_netscape()

        assert "# Netscape HTTP Cookie File" in content
        assert ".youtube.com" in content
        assert "SID" in content

    def test_export_writes_to_file(
        self, sample_cookie_file: str, tmp_path: Path
    ) -> None:
        """Test export writes to specified file."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        output_path = tmp_path / "exported_cookies.txt"

        manager.export_netscape(str(output_path))

        assert output_path.exists()
        assert "# Netscape HTTP Cookie File" in output_path.read_text()

    def test_exported_cookies_contain_required_fields(
        self, sample_cookie_file: str
    ) -> None:
        """Test exported cookies have all required fields."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        content = manager.export_netscape()

        lines = content.strip().split("\n")
        cookie_lines = [line for line in lines if not line.startswith("#")]

        for line in cookie_lines:
            fields = line.split("\t")
            assert len(fields) == 7


class TestEarliestExpiry:
    """Tests for earliest expiry detection."""

    def test_returns_earliest_timestamp(self, sample_cookie_file: str) -> None:
        """Test that earliest expiry timestamp is returned."""
        manager = YouTubeCookieManager(str(sample_cookie_file))
        earliest = manager.get_earliest_expiry()

        assert earliest is not None
        assert earliest == 1807831611  # __Secure-1PSIDTS

    def test_returns_none_when_no_expiry(self, minimal_cookie_file: str) -> None:
        """Test None is returned when no expirations set."""
        manager = YouTubeCookieManager(str(minimal_cookie_file))

        # Modify a cookie to have no expiry
        manager.cookies["__Secure-3PSID"]["expires"] = None
        manager.cookies["__Secure-3PAPISID"]["expires"] = None

        earliest = manager.get_earliest_expiry()
        assert earliest is None


class TestValidate:
    """Tests for cookie validation."""

    @patch("yt_cm.core.http_client.urlopen")
    def test_validate_returns_valid_for_successful_response(
        self, mock_urlopen: MagicMock, sample_cookie_file: str
    ) -> None:
        """Test validation returns valid for successful YouTube response."""
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html><body>YouTube Home</body></html>"
        mock_response.headers.get.return_value = ""
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        manager = YouTubeCookieManager(str(sample_cookie_file))
        result = manager.validate()

        assert result["valid"] is True
        assert "session active" in result["message"]

    @patch("yt_cm.core.http_client.urlopen")
    def test_validate_returns_invalid_for_signin_redirect(
        self, mock_urlopen: MagicMock, sample_cookie_file: str
    ) -> None:
        """Test validation returns invalid for sign-in redirect."""
        mock_response = MagicMock()
        mock_response.read.return_value = (
            b"<html><body>Sign in with Google</body></html>"
        )
        mock_response.headers.get.return_value = ""
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        manager = YouTubeCookieManager(str(sample_cookie_file))
        result = manager.validate()

        assert result["valid"] is False
        assert "sign in" in result["message"].lower()


class TestRenewSession:
    """Tests for session renewal."""

    @patch("yt_cm.core.http_client.urlopen")
    def test_renew_returns_success_for_valid_cookie(
        self, mock_urlopen: MagicMock, sample_cookie_file: str
    ) -> None:
        """Test renew returns success for valid cookie."""
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html><body>YouTube Home</body></html>"
        mock_response.headers.get.return_value = ""
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        manager = YouTubeCookieManager(str(sample_cookie_file))
        result = manager.renew_session()

        assert result["renewed"] is True
        assert "cookie_expiry" in result
        assert len(result["cookies"]) == 4

    @patch("yt_cm.core.http_client.urlopen")
    def test_renew_includes_expiry_info(
        self, mock_urlopen: MagicMock, sample_cookie_file: str
    ) -> None:
        """Test renew includes cookie expiration information."""
        mock_response = MagicMock()
        mock_response.read.return_value = b"<html><body>YouTube Home</body></html>"
        mock_response.headers.get.return_value = ""
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        manager = YouTubeCookieManager(str(sample_cookie_file))
        result = manager.renew_session()

        assert "cookie_expiry" in result
        assert "SID" in result["cookie_expiry"]
        assert "expires_timestamp" in result["cookie_expiry"]["SID"]
        assert "expires_date_utc" in result["cookie_expiry"]["SID"]

    @patch("yt_cm.core.http_client.urlopen")
    def test_renew_fails_for_expired_cookie(
        self, mock_urlopen: MagicMock, expired_cookie_file: str
    ) -> None:
        """Test renew fails for expired cookie."""
        mock_response = MagicMock()
        mock_response.read.return_value = (
            b"<html><body>Sign in with Google</body></html>"
        )
        mock_response.headers.get.return_value = ""
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        manager = YouTubeCookieManager(str(expired_cookie_file))
        result = manager.renew_session()

        assert result["renewed"] is False
        assert "Cannot renew" in result["message"]
