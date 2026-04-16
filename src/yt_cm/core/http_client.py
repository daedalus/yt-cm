"""HTTP client adapter for YouTube API communication."""

import gzip
import json
import zlib
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class HttpClient:
    """Simple HTTP client with cookie support and gzip decompression.

    Handles requests to YouTube API with proper headers and response parsing.
    """

    DEFAULT_HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
    }

    def __init__(self, timeout: int = 30) -> None:
        """Initialize HTTP client.

        Args:
            timeout: Request timeout in seconds.
        """
        self.timeout = timeout

    def get(
        self,
        url: str,
        cookie_header: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any] | None:
        """Make GET request to URL.

        Args:
            url: Target URL.
            cookie_header: Cookie header string.
            headers: Additional headers to merge.

        Returns:
            Response dict with 'text' or 'error' key, or None on exception.
        """
        request_headers = self.DEFAULT_HEADERS.copy()
        if headers:
            request_headers.update(headers)
        if cookie_header:
            request_headers["Cookie"] = cookie_header

        request = Request(url, headers=request_headers)

        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw_content = response.read()
                content_encoding = response.headers.get("Content-Encoding", "")

                if "gzip" in content_encoding:
                    try:
                        content = gzip.decompress(raw_content).decode("utf-8")
                    except Exception:  # noqa: BLE001
                        content = raw_content.decode("utf-8", errors="replace")
                elif "deflate" in content_encoding:
                    try:
                        content = zlib.decompress(raw_content).decode("utf-8")
                    except Exception:  # noqa: BLE001
                        content = raw_content.decode("utf-8", errors="replace")
                else:
                    content = raw_content.decode("utf-8", errors="replace")

                return {"text": content[:2000], "status": response.status}

        except HTTPError as e:
            return {"error": str(e), "code": e.code}
        except URLError as e:
            return {"error": str(e.reason)}
        except Exception as e:
            return {"error": str(e)}

    def post(
        self,
        url: str,
        data: dict[str, Any] | None = None,
        cookie_header: str | None = None,
    ) -> dict[str, Any] | None:
        """Make POST request to URL with JSON body.

        Args:
            url: Target URL.
            data: JSON-serializable body data.
            cookie_header: Cookie header string.

        Returns:
            Parsed JSON response or dict with 'error' key.
        """
        request_headers = self.DEFAULT_HEADERS.copy()
        request_headers["Content-Type"] = "application/json"
        request_headers["Origin"] = "https://www.youtube.com"
        request_headers["Referer"] = "https://www.youtube.com/"

        if cookie_header:
            request_headers["Cookie"] = cookie_header

        body = json.dumps(data).encode("utf-8") if data else None
        request = Request(url, data=body, headers=request_headers)

        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw_content = response.read()
                content_encoding = response.headers.get("Content-Encoding", "")

                if "gzip" in content_encoding:
                    try:
                        content = gzip.decompress(raw_content).decode("utf-8")
                    except Exception:  # noqa: BLE001
                        content = raw_content.decode("utf-8", errors="replace")
                else:
                    content = raw_content.decode("utf-8", errors="replace")

                try:
                    result = json.loads(content)
                    if isinstance(result, dict):
                        return result
                    return {"raw": content[:500]}
                except json.JSONDecodeError:
                    return {"raw": content[:500]}

        except HTTPError as e:
            return {"error": str(e), "code": e.code}
        except URLError as e:
            return {"error": str(e.reason)}
        except Exception as e:
            return {"error": str(e)}
