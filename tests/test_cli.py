"""Tests for CLI commands."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from yt_cm.cli.commands import daemonize, main


class TestDaemonize:
    """Tests for daemonize function."""

    def test_daemonize_runs_without_error(self) -> None:
        """Test that daemonize function runs without crashing.

        We mock os.fork and open to avoid actually forking and accessing /dev/null.
        First fork returns 0 (child process), second fork returns 0 (child of daemon).
        """
        mock_stdin = MagicMock()
        mock_stdin.fileno.return_value = 0
        mock_file = MagicMock()
        mock_file.fileno.return_value = 0
        with patch("os.fork", side_effect=[0, 0]):
            with patch("os.chdir"):
                with patch("os.setsid"):
                    with patch("os.umask"):
                        with patch("os.dup2"):
                            with patch("builtins.open", return_value=mock_file):
                                with patch("sys.stdin", mock_stdin):
                                    daemonize()

    def test_daemonize_first_fork_fails(self) -> None:
        """Test daemonize handles first fork failure."""
        with patch("os.fork", side_effect=OSError("Fork failed")):
            with pytest.raises(SystemExit) as exc_info:
                daemonize()
            assert exc_info.value.code == 1

    def test_daemonize_second_fork_fails(self) -> None:
        """Test daemonize handles second fork failure."""
        with patch("os.fork", side_effect=[0, OSError("Fork failed")]):
            with patch("os.chdir"):
                with patch("os.setsid"):
                    with patch("os.umask"):
                        with pytest.raises(SystemExit) as exc_info:
                            daemonize()
            assert exc_info.value.code == 1

    def test_daemonize_parent_exits_on_first_fork(self) -> None:
        """Test daemonize parent process exits after first fork."""
        with patch("os.fork", return_value=9999):
            with pytest.raises(SystemExit) as exc_info:
                daemonize()
            assert exc_info.value.code == 0

    def test_daemonize_parent_exits_on_second_fork(self) -> None:
        """Test daemonize parent process exits after second fork."""
        with patch("os.fork", side_effect=[0, 9999]):
            with patch("os.chdir"):
                with patch("os.setsid"):
                    with patch("os.umask"):
                        with pytest.raises(SystemExit) as exc_info:
                            daemonize()
            assert exc_info.value.code == 0


class TestCLIIntegration:
    """Integration tests for CLI."""

    def test_import_main(self) -> None:
        """Test that main can be imported."""
        from yt_cm.cli import main as main_imported

        assert main_imported is not None

    def test_validate_command_file_not_found(self) -> None:
        """Test validate command handles FileNotFoundError."""
        with patch("sys.argv", ["yt-cm", "nonexistent.txt", "validate"]):
            result = main()
            assert result == 1

    def test_validate_command_success(self) -> None:
        """Test validate command returns success."""
        cookie_file = Path(__file__).parent / "fixtures" / "cookies.txt"
        cookie_file.parent.mkdir(exist_ok=True)
        cookie_file.write_text(
            "# Netscape HTTP Cookie File\n"
            ".youtube.com\tTRUE\t/\tTRUE\t9999999999\tauth\tvalue\n"
        )
        try:
            with patch("sys.argv", ["yt-cm", str(cookie_file), "validate"]):
                result = main()
                assert result == 0
        finally:
            cookie_file.unlink(missing_ok=True)

    def test_renew_command_file_not_found(self) -> None:
        """Test renew command handles FileNotFoundError."""
        with patch("sys.argv", ["yt-cm", "nonexistent.txt", "renew"]):
            result = main()
            assert result == 1

    def test_auth_info_command_file_not_found(self) -> None:
        """Test auth-info command handles FileNotFoundError."""
        with patch("sys.argv", ["yt-cm", "nonexistent.txt", "auth-info"]):
            result = main()
            assert result == 1

    def test_export_command_file_not_found(self) -> None:
        """Test export command handles FileNotFoundError."""
        with patch("sys.argv", ["yt-cm", "nonexistent.txt", "export"]):
            result = main()
            assert result == 1

    def test_stop_command_no_pid_file(self) -> None:
        """Test stop command when no daemon is running."""
        with patch("sys.argv", ["yt-cm", "cookies.txt", "stop"]):
            result = main()
            assert result == 1

    def test_status_command_no_daemon(self) -> None:
        """Test status command when no daemon is running."""
        with patch("sys.argv", ["yt-cm", "cookies.txt", "status"]):
            result = main()
            assert result == 1

    def test_auth_info_command_success(self) -> None:
        """Test auth-info command returns success."""
        cookie_file = Path(__file__).parent / "fixtures" / "cookies.txt"
        cookie_file.parent.mkdir(exist_ok=True)
        cookie_file.write_text(
            "# Netscape HTTP Cookie File\n"
            ".youtube.com\tTRUE\t/\tTRUE\t9999999999\tauth\tvalue\n"
        )
        try:
            with patch("sys.argv", ["yt-cm", str(cookie_file), "auth-info"]):
                result = main()
                assert result == 0
        finally:
            cookie_file.unlink(missing_ok=True)

    def test_export_command_to_stdout(self) -> None:
        """Test export command outputs to stdout."""
        cookie_file = Path(__file__).parent / "fixtures" / "cookies.txt"
        cookie_file.parent.mkdir(exist_ok=True)
        cookie_file.write_text(
            "# Netscape HTTP Cookie File\n"
            ".youtube.com\tTRUE\t/\tTRUE\t9999999999\tauth\tvalue\n"
        )
        try:
            with patch("sys.argv", ["yt-cm", str(cookie_file), "export"]):
                result = main()
                assert result == 0
        finally:
            cookie_file.unlink(missing_ok=True)

    def test_export_command_to_file(self) -> None:
        """Test export command writes to file."""
        cookie_file = Path(__file__).parent / "fixtures" / "cookies.txt"
        cookie_file.parent.mkdir(exist_ok=True)
        cookie_file.write_text(
            "# Netscape HTTP Cookie File\n"
            ".youtube.com\tTRUE\t/\tTRUE\t9999999999\tauth\tvalue\n"
        )
        output_file = Path(__file__).parent / "fixtures" / "exported.txt"
        try:
            with patch(
                "sys.argv",
                ["yt-cm", str(cookie_file), "export", "-o", str(output_file)],
            ):
                result = main()
                assert result == 0
                assert output_file.exists()
        finally:
            cookie_file.unlink(missing_ok=True)
            output_file.unlink(missing_ok=True)
