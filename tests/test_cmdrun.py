"""Tests for cmdrun."""
import os
import tempfile
import pytest
from cmdrun import CommandRunner


@pytest.fixture
def cmd():
    return CommandRunner()


def test_run_string(cmd):
    result = cmd.run("echo hello")
    assert result.ok
    assert "hello" in result.stdout


def test_run_list(cmd):
    result = cmd.run(["echo", "hello"])
    assert result.ok
    assert "hello" in result.stdout


def test_cd_valid(cmd, tmp_path):
    cmd.cd(str(tmp_path))
    assert cmd.cwd == str(tmp_path)


def test_cd_invalid(cmd):
    with pytest.raises(ValueError, match="Directory not found"):
        cmd.cd("/this/does/not/exist/at/all")


def test_run_in_directory(cmd, tmp_path):
    cmd.cd(str(tmp_path))
    result = cmd.run("echo test")
    assert result.ok


def test_log_has_entries(cmd):
    cmd.run("echo one")
    cmd.run("echo two")
    assert len(cmd.log_entries) == 2


def test_log_string(cmd):
    cmd.run("echo hello")
    assert "echo hello" in cmd.log
    assert "exit: 0" in cmd.log


def test_clear_log(cmd):
    cmd.run("echo hi")
    cmd.clear_log()
    assert cmd.log_entries == []


def test_returncode_nonzero(cmd):
    result = cmd.run("exit 1")
    assert not result.ok
    assert result.returncode != 0


def test_raise_on_error(cmd):
    with pytest.raises(RuntimeError):
        cmd.run("exit 42", raise_on_error=True)


def test_save_log_txt(cmd, tmp_path):
    cmd.run("echo saving")
    out = tmp_path / "log.txt"
    cmd.save_log(str(out), fmt="txt")
    assert out.exists()
    content = out.read_text()
    assert "echo saving" in content


def test_save_log_json(cmd, tmp_path):
    import json
    cmd.run("echo json")
    out = tmp_path / "log.json"
    cmd.save_log(str(out), fmt="json")
    data = json.loads(out.read_text())
    assert isinstance(data, list)
    assert any("echo json" in e["command"] for e in data)


def test_bool_result(cmd):
    assert bool(cmd.run("echo ok"))


def test_verbose_does_not_crash(tmp_path):
    cmd = CommandRunner(verbose=True)
    cmd.cd(str(tmp_path))
    cmd.run("echo verbose")