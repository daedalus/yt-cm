"""Test fixtures and configuration."""

import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def sample_cookie_file() -> Path:
    """Create a temporary Netscape-format cookie file.

    Returns:
        Path to temporary cookie file.
    """
    content = """# Netscape HTTP Cookie File
.youtube.com\tTRUE\t/\tTRUE\t1809975208\tSID\ttest_sid_value
.youtube.com\tTRUE\t/\tTRUE\t1809975208\t__Secure-3PSID\ttest_secure_psid
.youtube.com\tTRUE\t/\tTRUE\t1807831611\t__Secure-1PSIDTS\ttest_secure_ts
.youtube.com\tTRUE\t/\tTRUE\t0\tVISITOR_INFO1_LIVE\ttest_visitor
"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write(content)
        return Path(f.name)


@pytest.fixture
def expired_cookie_file() -> Path:
    """Create a temporary cookie file with expired cookies.

    Returns:
        Path to temporary cookie file with expired cookies.
    """
    content = """# Netscape HTTP Cookie File
.youtube.com\tTRUE\t/\tTRUE\t1000000000\tSID\ttest_sid_value
.youtube.com\tTRUE\t/\tTRUE\t1000000000\t__Secure-3PSID\ttest_secure_psid
"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write(content)
        return Path(f.name)


@pytest.fixture
def minimal_cookie_file() -> Path:
    """Create a minimal cookie file with only essential cookies.

    Returns:
        Path to minimal cookie file.
    """
    content = """# Netscape HTTP Cookie File
.youtube.com\tTRUE\t/\tTRUE\t1809975208\t__Secure-3PSID\ttest_value
.youtube.com\tTRUE\t/\tTRUE\t1809975208\t__Secure-3PAPISID\ttest_papisid
"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write(content)
        return Path(f.name)


@pytest.fixture
def nonexistent_file() -> Path:
    """Return path to nonexistent file.

    Returns:
        Path that doesn't exist.
    """
    return Path("/nonexistent/cookie/file.txt")
