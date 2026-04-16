"""Tests for CookieDaemon service."""

import os
import signal
import threading
from pathlib import Path
from unittest.mock import MagicMock, patch

from pytest import CaptureFixture

from yt_cm.services import CookieDaemon
from yt_cm.services.daemon import status_daemon, stop_daemon


class TestCookieDaemonInit:
    """Tests for CookieDaemon initialization."""

    def test_initializes_with_defaults(self, sample_cookie_file: str) -> None:
        """Test daemon initializes with default values."""
        daemon = CookieDaemon(sample_cookie_file)

        assert daemon.cookie_file == sample_cookie_file
        assert daemon.interval == 3600
        assert daemon.running is True
        assert daemon.pid_file is None
        assert daemon.log_file is None

    def test_initializes_with_custom_values(self, sample_cookie_file: str) -> None:
        """Test daemon initializes with custom values."""
        daemon = CookieDaemon(
            cookie_file=sample_cookie_file,
            interval=60,
            pid_file="/tmp/test.pid",
            log_file="/tmp/test.log",
        )

        assert daemon.interval == 60
        assert daemon.pid_file == Path("/tmp/test.pid")
        assert daemon.log_file == Path("/tmp/test.log")


class TestDaemonSignals:
    """Tests for signal handling."""

    def test_sets_up_signal_handlers(self, sample_cookie_file: str) -> None:
        """Test that signal handlers are registered."""
        daemon = CookieDaemon(sample_cookie_file)

        assert daemon.signal_handler is not None

    def test_signal_handler_stops_daemon(self, sample_cookie_file: str) -> None:
        """Test that SIGTERM stops the daemon."""
        daemon = CookieDaemon(sample_cookie_file)
        daemon.signal_handler(signal.SIGTERM, None)

        assert daemon.running is False


class TestDaemonPidFile:
    """Tests for PID file management."""

    def test_write_pid_creates_file(
        self, sample_cookie_file: str, tmp_path: Path
    ) -> None:
        """Test that PID file is created when writing."""
        pid_file = tmp_path / "test.pid"
        daemon = CookieDaemon(sample_cookie_file, pid_file=str(pid_file))

        daemon.write_pid()

        assert pid_file.exists()
        assert pid_file.read_text() == str(os.getpid())

    def test_remove_pid_deletes_file(
        self, sample_cookie_file: str, tmp_path: Path
    ) -> None:
        """Test that PID file is deleted when removing."""
        pid_file = tmp_path / "test.pid"
        pid_file.write_text("12345")
        daemon = CookieDaemon(sample_cookie_file, pid_file=str(pid_file))

        daemon.remove_pid()

        assert not pid_file.exists()

    def test_remove_pid_handles_missing_file(
        self, sample_cookie_file: str, tmp_path: Path
    ) -> None:
        """Test that removing non-existent PID file doesn't error."""
        pid_file = tmp_path / "nonexistent.pid"
        daemon = CookieDaemon(sample_cookie_file, pid_file=str(pid_file))

        daemon.remove_pid()  # Should not raise


class TestDaemonLogging:
    """Tests for daemon logging."""

    def test_log_to_stdout(
        self, sample_cookie_file: str, capsys: CaptureFixture
    ) -> None:
        """Test logging to stdout."""
        daemon = CookieDaemon(sample_cookie_file)
        daemon.log("Test message")

        captured = capsys.readouterr()
        assert "Test message" in captured.out
        assert "INFO" in captured.out

    def test_log_to_file(self, sample_cookie_file: str, tmp_path: Path) -> None:
        """Test logging to file."""
        log_file = tmp_path / "daemon.log"
        daemon = CookieDaemon(sample_cookie_file, log_file=str(log_file))

        daemon.log("File test message")

        assert log_file.exists()
        assert "File test message" in log_file.read_text()


class TestStopDaemon:
    """Tests for stop_daemon function."""

    def test_stop_nonexistent_pid_file(self) -> None:
        """Test stopping when no PID file exists."""
        result = stop_daemon("/nonexistent/pid/file.pid")
        assert result == 1

    def test_stop_with_invalid_pid(self, tmp_path: Path) -> None:
        """Test stopping with stale PID file."""
        pid_file = tmp_path / "test.pid"
        pid_file.write_text("999999")

        result = stop_daemon(str(pid_file))

        assert result == 1
        assert not pid_file.exists()  # Should be cleaned up


class TestStatusDaemon:
    """Tests for status_daemon function."""

    def test_status_nonexistent_pid_file(self) -> None:
        """Test status when no PID file exists."""
        result = status_daemon("/nonexistent/pid/file.pid")
        assert result == 1

    def test_status_with_stale_pid(self, tmp_path: Path) -> None:
        """Test status with stale PID file."""
        pid_file = tmp_path / "test.pid"
        pid_file.write_text("999999")

        result = status_daemon(str(pid_file))

        assert result == 1
        assert not pid_file.exists()  # Should be cleaned up


class TestDaemonRun:
    """Tests for daemon run loop."""

    @patch("yt_cm.services.daemon.YouTubeCookieManager")
    def test_daemon_run_loop(
        self, mock_manager_class: MagicMock, sample_cookie_file: str
    ) -> None:
        """Test daemon run loop executes."""
        mock_manager = MagicMock()
        mock_manager.renew_session.return_value = {
            "renewed": True,
            "message": "Success",
            "cookie_expiry": {},
        }
        mock_manager.get_earliest_expiry.return_value = None
        mock_manager_class.return_value = mock_manager

        daemon = CookieDaemon(sample_cookie_file, interval=1)

        def stop_after_delay() -> None:
            import time

            time.sleep(0.5)
            daemon.running = False

        thread = threading.Thread(target=stop_after_delay)
        thread.start()

        daemon.run()

        thread.join()

        assert mock_manager.reload_cookies.call_count >= 1
        assert mock_manager.renew_session.call_count >= 1
