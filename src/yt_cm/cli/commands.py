"""CLI commands for yt-cm."""

import argparse
import json
import os
import sys

from yt_cm.core import YouTubeCookieManager
from yt_cm.services import CookieDaemon
from yt_cm.services.daemon import status_daemon, stop_daemon


def daemonize() -> None:
    """Fork the process into a daemon.

    Performs double-fork to properly daemonize the process.
    """
    try:
        pid = os.fork()
        if pid > 0:
            sys.exit(0)
    except OSError as e:
        sys.stderr.write(f"Fork failed: {e}\n")
        sys.exit(1)

    os.chdir("/")
    os.setsid()
    os.umask(0)

    try:
        pid = os.fork()
        if pid > 0:
            sys.exit(0)
    except OSError as e:
        sys.stderr.write(f"Second fork failed: {e}\n")
        sys.exit(1)

    sys.stdout.flush()
    sys.stderr.flush()

    with open("/dev/null") as f:
        os.dup2(f.fileno(), sys.stdin.fileno())


def main() -> int:
    """Main CLI entry point.

    Returns:
        Exit code (0 for success, non-zero for failure).
    """
    parser = argparse.ArgumentParser(
        description="YouTube Cookie Manager - Validate and renew YouTube cookies",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  yt-cm cookies.txt validate
  yt-cm cookies.txt renew
  yt-cm cookies.txt auth-info
  yt-cm cookies.txt export -o new_cookies.txt
  yt-cm cookies.txt daemon --interval 3600
  yt-cm cookies.txt stop
  yt-cm cookies.txt status
        """,
    )

    parser.add_argument("cookie_file", help="Path to Netscape format cookie file")
    parser.add_argument(
        "action",
        choices=[
            "validate",
            "renew",
            "auth-info",
            "export",
            "daemon",
            "stop",
            "status",
        ],
        help="Action to perform",
    )
    parser.add_argument("-o", "--output", help="Output file for export action")
    parser.add_argument(
        "--interval",
        type=int,
        default=3600,
        help="Renewal interval in seconds (default: 3600 = 1 hour)",
    )
    parser.add_argument(
        "--pid-file",
        default="~/.config/yt-cm/daemon.pid",
        help="PID file location (default: ~/.config/yt-cm/daemon.pid)",
    )
    parser.add_argument(
        "--log-file",
        default="~/.config/yt-cm/daemon.log",
        help="Log file location (default: ~/.config/yt-cm/daemon.log)",
    )
    parser.add_argument(
        "--foreground",
        "-f",
        action="store_true",
        help="Run daemon in foreground (don't fork)",
    )

    args = parser.parse_args()

    pid_file = os.path.expanduser(args.pid_file)
    log_file = os.path.expanduser(args.log_file)

    if args.action == "stop":
        return stop_daemon(pid_file)

    if args.action == "status":
        return status_daemon(pid_file)

    try:
        manager = YouTubeCookieManager(args.cookie_file)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return 1
    except Exception as e:
        print(f"Error loading cookies: {e}")
        return 1

    if args.action == "validate":
        result = manager.validate()
        print(json.dumps(result, indent=2))

    elif args.action == "renew":
        result = manager.renew_session()
        print(json.dumps(result, indent=2))

        if result["renewed"]:
            print("\n[+] Session renewed. Cookie remains valid.")
        else:
            print("\n[!] Session renewal failed. Cookie may be expired.")

    elif args.action == "auth-info":
        result = manager.get_auth_info()
        print(json.dumps(result, indent=2))

    elif args.action == "export":
        content = manager.export_netscape(args.output)
        if args.output:
            print(f"Exported to: {args.output}")
        else:
            print(content)

    elif args.action == "daemon":
        daemon = CookieDaemon(
            cookie_file=args.cookie_file,
            interval=args.interval,
            pid_file=pid_file,
            log_file=log_file,
        )

        if not args.foreground:
            daemonize()

        daemon.run()

    return 0
