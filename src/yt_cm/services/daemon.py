"""Cookie daemon service for continuous session renewal."""

import os
import signal
import time
from pathlib import Path

from yt_cm.core import YouTubeCookieManager


class CookieDaemon:
    """Daemon for continuous YouTube cookie renewal.

    Runs in background, periodically refreshing YouTube sessions to keep
    cookies active.

    Attributes:
        cookie_file: Path to cookie file.
        interval: Renewal interval in seconds.
        pid_file: Path to PID file.
        log_file: Path to log file.
    """

    def __init__(
        self,
        cookie_file: str,
        interval: int = 3600,
        pid_file: str | None = None,
        log_file: str | None = None,
    ) -> None:
        """Initialize the daemon.

        Args:
            cookie_file: Path to Netscape-format cookie file.
            interval: Seconds between renewal attempts (default: 3600).
            pid_file: Path for PID file, or None for no PID file.
            log_file: Path for log file, or None for stdout only.
        """
        self.cookie_file = cookie_file
        self.interval = interval
        self.pid_file = Path(pid_file) if pid_file else None
        self.log_file = Path(log_file) if log_file else None
        self.running = True
        self.manager: YouTubeCookieManager | None = None

    def log(self, message: str, level: str = "INFO") -> None:
        """Write log message with timestamp.

        Args:
            message: Log message content.
            level: Log level (INFO, ERROR, etc.).
        """
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        log_line = f"[{timestamp}] [{level}] {message}\n"

        if self.log_file:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_file, "a") as f:
                f.write(log_line)

        print(log_line.rstrip())

    def write_pid(self) -> None:
        """Write current PID to pid_file."""
        if self.pid_file:
            self.pid_file.parent.mkdir(parents=True, exist_ok=True)
            self.pid_file.write_text(str(os.getpid()))

    def remove_pid(self) -> None:
        """Remove PID file if it exists."""
        if self.pid_file and self.pid_file.exists():
            self.pid_file.unlink()

    def signal_handler(self, _signum: int, _frame: object) -> None:
        """Handle shutdown signals.

        Args:
            signum: Signal number.
            frame: Current stack frame.
        """
        self.log("Received shutdown signal, stopping...")
        self.running = False

    def run(self) -> None:
        """Run the daemon loop.

        Handles SIGTERM and SIGINT for graceful shutdown.
        """
        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGINT, self.signal_handler)

        self.write_pid()
        self.log(f"Daemon started, cookie file: {self.cookie_file}")
        self.log(f"Renewal interval: {self.interval} seconds")

        self.manager = YouTubeCookieManager(self.cookie_file)

        while self.running:
            try:
                if self.manager:
                    self.manager.reload_cookies()

                self.log("Attempting to renew session...")
                if self.manager:
                    result = self.manager.renew_session()

                    if result["renewed"]:
                        self.log("Session renewed successfully")
                        if "cookie_expiry" in result:
                            expiry_info = result["cookie_expiry"]
                            if expiry_info:
                                earliest = min(
                                    e["expires_timestamp"] for e in expiry_info.values()
                                )
                                time_until = earliest - time.time()
                                if time_until > 0:
                                    self.log(
                                        f"Earliest cookie expires in {time_until / 3600:.1f} hours"
                                    )
                                else:
                                    self.log(
                                        "Cookies may be expired, renewal confirms session active"
                                    )
                    else:
                        self.log(
                            f"Renewal failed: {result.get('message', 'Unknown error')}",
                            "ERROR",
                        )

                next_run = self.interval
                if self.manager:
                    earliest = self.manager.get_earliest_expiry()
                    if earliest:
                        time_until_expiry = earliest - time.time()
                        if time_until_expiry < self.interval * 2:
                            next_run = max(300, int(time_until_expiry / 2))
                            self.log(
                                f"Cookie expiring soon, next run in {next_run} seconds"
                            )

                for _ in range(next_run):
                    if not self.running:
                        break
                    time.sleep(1)

            except Exception as e:
                self.log(f"Error during renewal: {e}", "ERROR")
                time.sleep(60)

        self.remove_pid()
        self.log("Daemon stopped")


def stop_daemon(pid_file: str) -> int:
    """Stop a running daemon.

    Args:
        pid_file: Path to PID file.

    Returns:
        Exit code (0 for success, 1 for failure).
    """
    pid_path = Path(pid_file)
    if not pid_path.exists():
        print(f"No PID file found at {pid_file}")
        return 1

    try:
        pid = int(pid_path.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        pid_path.unlink()
        print(f"Daemon (PID {pid}) stopped")
        return 0
    except ProcessLookupError:
        print("Process not found, removing stale PID file")
        pid_path.unlink()
        return 1
    except Exception as e:
        print(f"Error stopping daemon: {e}")
        return 1


def status_daemon(pid_file: str) -> int:
    """Check daemon status.

    Args:
        pid_file: Path to PID file.

    Returns:
        Exit code (0 for running, 1 for not running).
    """
    pid_path = Path(pid_file)
    if not pid_path.exists():
        print("Daemon not running (no PID file)")
        return 1

    try:
        pid = int(pid_path.read_text().strip())
        os.kill(pid, 0)
        print(f"Daemon is running (PID {pid})")
        return 0
    except ProcessLookupError:
        print("Daemon not running (stale PID file)")
        pid_path.unlink()
        return 1
    except Exception as e:
        print(f"Error checking status: {e}")
        return 1
