# SPEC.md — yt-cm

## Purpose

yt-cm (YouTube Cookie Manager) is a CLI tool for managing YouTube authentication cookies in Netscape format. It validates cookie authenticity, refreshes sessions, and can run as a daemon to continuously keep sessions active.

## Scope

### In Scope
- Parse and validate Netscape-format cookie files
- Verify cookie validity against YouTube API
- Extract and display cookie expiration information
- Report on authentication cookie presence (SID, HSID, SSID, APISID, SAPISID, LOGIN_INFO)
- Export cookies back to Netscape format
- Daemon mode for continuous session renewal
- Support for both legacy and `__Secure-` prefixed cookies

### Not in Scope
- Cookie acquisition (must be exported from browser)
- OAuth token management
- Two-factor authentication handling
- YouTube API quota management
- Browser automation

## Public API

### CLI Commands

```bash
yt-cm <cookie_file> validate    # Validate cookie against YouTube
yt-cm <cookie_file> renew       # Validate and refresh session
yt-cm <cookie_file> auth-info   # Show authentication cookie status
yt-cm <cookie_file> export [-o FILE]  # Export cookies to file
yt-cm <cookie_file> daemon [--interval SECONDS] [--foreground]  # Run as daemon
yt-cm <cookie_file> stop         # Stop daemon
yt-cm <cookie_file> status      # Check daemon status
```

### Python API

```python
from yt_cm import YouTubeCookieManager

manager = YouTubeCookieManager("cookies.txt")
result = manager.validate()      # Returns dict with valid, message, cookies
result = manager.renew_session() # Returns dict with renewed, message, cookie_expiry
result = manager.get_auth_info()  # Returns dict with all_present, missing_cookies
result = manager.export_netscape()  # Returns string, optionally writes to file
```

## Data Formats

### Cookie File (Netscape Format)
```
# Netscape HTTP Cookie File
.domain.com	TRUE	/	FALSE	1809975208	cookie_name	cookie_value
```

### JSON Output
```json
{
  "renewed": true,
  "message": "Session refreshed successfully - cookie is valid",
  "timestamp": 1776298899.1598716,
  "cookies": ["__Secure-3PSID", "SID", ...],
  "cookie_expiry": {
    "__Secure-3PSID": {
      "expires_timestamp": 1809975208,
      "expires_date_utc": "2027-05-10 18:53:28",
      "expired": false
    }
  }
}
```

## Edge Cases

1. **Expired cookies**: Return `renewed: false` with clear message
2. **Missing auth cookies**: Report which specific cookies (SID, HSID, etc.) are missing
3. **Gzip-compressed responses**: Handle Content-Encoding: gzip properly
4. **Cookie file not found**: Raise `FileNotFoundError` with clear message
5. **Network errors**: Return error dict with HTTP status codes
6. **Stale PID files**: Clean up stale daemon PID files on status/stop
7. **Cookie file updated externally**: Reload cookies on each daemon iteration
8. **Invalid cookie format**: MozillaCookieJar handles parsing errors gracefully
9. **Multiple cookie domains**: Support both .youtube.com and youtube.com domains
10. **Daemon already running**: Detect existing PID and refuse to start

## Performance & Constraints

- Cookie renewal should complete within 30 seconds
- Memory footprint < 50MB for daemon mode
- Reload cookie file on each renewal cycle (handles external updates)
- Single-threaded operation (no parallel requests)
- Pure stdlib only (except testing dependencies)
