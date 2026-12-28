from unittest.mock import patch

from app.utils.approval import request_approval


def test_request_approval_returns_none_when_not_a_tty():
    with patch("sys.stdin.isatty", return_value=False):
        result = request_approval("Approve? ", timeout_seconds=1)
        assert result is None


def test_request_approval_returns_true_for_yes():
    with patch("sys.stdin.isatty", return_value=True), \
         patch("builtins.input", return_value="y"):
        result = request_approval("Approve? ", timeout_seconds=2)
        assert result is True


def test_request_approval_returns_false_for_no():
    with patch("sys.stdin.isatty", return_value=True), \
         patch("builtins.input", return_value="n"):
        result = request_approval("Approve? ", timeout_seconds=2)
        assert result is False


def test_request_approval_returns_false_for_garbage_input():
    with patch("sys.stdin.isatty", return_value=True), \
         patch("builtins.input", return_value="maybe"):
        result = request_approval("Approve? ", timeout_seconds=2)
        assert result is False
