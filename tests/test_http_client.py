"""Tests for HTTP client."""

from unittest.mock import MagicMock, patch

import pytest

from yt_cm.core.http_client import HttpClient


class TestHttpClientInit:
    """Tests for HttpClient initialization."""

    def test_initializes_with_default_timeout(self) -> None:
        """Test client initializes with default timeout."""
        client = HttpClient()
        assert client.timeout == 30

    def test_initializes_with_custom_timeout(self) -> None:
        """Test client initializes with custom timeout."""
        client = HttpClient(timeout=60)
        assert client.timeout == 60


class TestHttpClientGet:
    """Tests for GET requests."""

    @patch("yt_cm.core.http_client.urlopen")
    def test_get_returns_text_on_success(self, mock_urlopen: MagicMock) -> None:
        """Test GET returns text content on success."""
        mock_response = MagicMock()
        mock_response.read.return_value = b"Hello World"
        mock_response.headers.get.return_value = ""
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        client = HttpClient()
        result = client.get("https://example.com")

        assert result is not None
        assert "text" in result
        assert result["text"] == "Hello World"

    @patch("yt_cm.core.http_client.urlopen")
    def test_get_handles_gzip_encoding(self, mock_urlopen: MagicMock) -> None:
        """Test GET handles gzip-encoded responses."""
        import gzip

        mock_response = MagicMock()
        compressed = gzip.compress(b"Hello World")
        mock_response.read.return_value = compressed
        mock_response.headers.get.return_value = "gzip"
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        client = HttpClient()
        result = client.get("https://example.com")

        assert result is not None
        assert "text" in result

    @patch("yt_cm.core.http_client.urlopen")
    def test_get_handles_deflate_encoding(self, mock_urlopen: MagicMock) -> None:
        """Test GET handles deflate-encoded responses."""
        import zlib

        mock_response = MagicMock()
        compressed = zlib.compress(b"Hello World")
        mock_response.read.return_value = compressed
        mock_response.headers.get.return_value = "deflate"
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        client = HttpClient()
        result = client.get("https://example.com")

        assert result is not None
        assert "text" in result

    @patch("yt_cm.core.http_client.urlopen")
    def test_get_adds_cookie_header(self, mock_urlopen: MagicMock) -> None:
        """Test GET adds cookie header when provided."""
        from urllib.request import Request

        mock_response = MagicMock()
        mock_response.read.return_value = b"Hello"
        mock_response.headers.get.return_value = ""
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        client = HttpClient()
        client.get("https://example.com", cookie_header="SID=abc123")

        call_args = mock_urlopen.call_args
        request: Request = call_args[0][0]
        assert request.get_header("Cookie") == "SID=abc123"

    @patch("yt_cm.core.http_client.urlopen")
    def test_get_handles_http_error(self, mock_urlopen: MagicMock) -> None:
        """Test GET handles HTTP errors."""
        from urllib.error import HTTPError

        mock_urlopen.side_effect = HTTPError(
            url="https://example.com",
            code=404,
            msg="Not Found",
            hdrs={},
            fp=None,
        )

        client = HttpClient()
        result = client.get("https://example.com")

        assert result is not None
        assert "error" in result

    @patch("yt_cm.core.http_client.urlopen")
    def test_get_handles_url_error(self, mock_urlopen: MagicMock) -> None:
        """Test GET handles URL errors."""
        from urllib.error import URLError

        mock_urlopen.side_effect = URLError("Connection refused")

        client = HttpClient()
        result = client.get("https://example.com")

        assert result is not None
        assert "error" in result

    @patch("yt_cm.core.http_client.urlopen")
    def test_get_handles_generic_exception(self, mock_urlopen: MagicMock) -> None:
        """Test GET handles generic exceptions."""
        mock_urlopen.side_effect = Exception("Unknown error")

        client = HttpClient()
        result = client.get("https://example.com")

        assert result is not None
        assert "error" in result


class TestHttpClientPost:
    """Tests for POST requests."""

    @patch("yt_cm.core.http_client.urlopen")
    def test_post_returns_json_on_success(self, mock_urlopen: MagicMock) -> None:
        """Test POST returns parsed JSON on success."""
        import json

        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({"key": "value"}).encode()
        mock_response.headers.get.return_value = ""
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        client = HttpClient()
        result = client.post("https://example.com/api", data={"key": "value"})

        assert result is not None
        assert isinstance(result, dict)

    @patch("yt_cm.core.http_client.urlopen")
    def test_post_handles_non_json_response(self, mock_urlopen: MagicMock) -> None:
        """Test POST handles non-JSON responses."""
        mock_response = MagicMock()
        mock_response.read.return_value = b"Not valid JSON"
        mock_response.headers.get.return_value = ""
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        client = HttpClient()
        result = client.post("https://example.com/api")

        assert result is not None
        assert "raw" in result

    @patch("yt_cm.core.http_client.urlopen")
    def test_post_handles_http_error(self, mock_urlopen: MagicMock) -> None:
        """Test POST handles HTTP errors."""
        from urllib.error import HTTPError

        mock_urlopen.side_effect = HTTPError(
            url="https://example.com",
            code=500,
            msg="Internal Server Error",
            hdrs={},
            fp=None,
        )

        client = HttpClient()
        result = client.post("https://example.com/api")

        assert result is not None
        assert "error" in result
