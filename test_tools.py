import subprocess
import tools

LINE_BACKEND = '{"Service":"backend","State":"running","Health":"healthy","ExitCode":0,"Labels":"很长的一串"}'
LINE_DB = '{"Service":"db","State":"exited","Health":"","ExitCode":0,"Labels":"很长的一串"}'

def test_ok(monkeypatch):
    def fake_run(*a, **k):
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout=LINE_BACKEND + "\n" + LINE_DB + "\n", stderr="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.compose_ps()
    assert result["ok"] is True
    assert result["containers"] == [
        {"service": "backend", "state": "running", "health": "healthy", "exit_code": 0},
        {"service": "db", "state": "exited", "health": "", "exit_code": 0},
    ]
def test_fail(monkeypatch):
    def fake_run(*a, **k):
        return subprocess.CompletedProcess(args=[], returncode=1,
                                           stdout=LINE_BACKEND + "\n" + LINE_DB + "\n", stderr="failed to connect to the docker API")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.compose_ps()
    assert result["ok"] is False
    assert "docker API" in result["error"]
def test_timeout(monkeypatch):
    def fake_run(*a, **k):
        raise subprocess.TimeoutExpired(cmd="docker", timeout=10)
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.compose_ps()
    assert result["ok"] is False
def test_no_containers(monkeypatch):
    def fake_run(*a, **k):
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="", stderr="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.compose_ps()
    assert result["ok"] is True
    assert result["containers"] == []
