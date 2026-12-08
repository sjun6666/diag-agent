import subprocess
import tools
import agent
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
def test_logs_ok(monkeypatch):
    def fake_run(*a, **k):
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="backend-1 "+ "\n"+"| INFO: Application startup complete.", stderr="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.compose_logs("backend",100)
    assert result["ok"] is True
    assert len(result["lines"]) == 2
def test_logs_empty(monkeypatch):
    def fake_run(*a, **k):
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="", stderr="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.compose_logs("backend",100)
    assert result["ok"] is True
    assert result["lines"] == []
def test_logs_bad_service(monkeypatch):
    calls=[]
    def fake_run(cmd,**k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="backend; rm -rf /", stderr="")

    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.compose_logs("backend; rm -rf /", 100)
    assert result["ok"] is False
    assert calls == []
def test_logs_redact(monkeypatch):
    calls =[]
    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="backend-1  | password=abc123", stderr="")

    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.compose_logs("backend", 100)  # Act
    assert "abc123" not in result["lines"][0]
    assert "password=***" in result["lines"][0]

def test_logs_tail_clamped(monkeypatch):
    calls =[]
    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout=LINE_BACKEND + "\n" + LINE_DB + "\n", stderr="")

    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    tools.compose_logs("backend", tail=1000)  # Act
    assert "200" in calls[0]
#新的
def test_run_timeout(monkeypatch):
    def fake_run(*a, **k):
        raise subprocess.TimeoutExpired(cmd="docker", timeout=10)    # 准备
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools._run(["docker", "ps"])                             # 执行：直接测 _run
    assert result["ok"] is False                                      # 断言
def test_run_not_found(monkeypatch):
    def fake_run(cmd, **k):
        raise FileNotFoundError
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    r=tools._run(["docker","ps"])
    assert r["ok"] is False

def test_logs_fail(monkeypatch):
    calls=[]
    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=1,
                                           stdout="", stderr="no such service")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result=tools.compose_logs("backend", 100)
    assert result["ok"] is False
    assert "no such service" in result["error"]

def test_logs_tail_none(monkeypatch):
    calls=[]
    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result=tools.compose_logs("backend", None)
    assert result["ok"] is False
    assert calls==[]

def test_logs_tail_str(monkeypatch):
    calls=[]
    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result=tools.compose_logs("backend", "50")
    assert result["ok"] is True
    assert "50" in calls[0]

def test_logs_service_int(monkeypatch):
    calls=[]
    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result=tools.compose_logs(123, 100)
    assert result["ok"] is False
    assert calls==[]
#新的

def test_run_tool_unknown(monkeypatch):
    result=agent.run_tool("rm_rf","{}")
    assert result["ok"] is False
    assert "不允许的工具" in result["error"]

def test_run_tool_bad_json(monkeypatch):
    result=agent.run_tool("compose_ps","{service:backend")
    assert result["ok"] is False

def test_run_tool_bad_arg(monkeypatch):
    result=agent.run_tool("compose_logs",'{"svc": "backend"}')
    assert result["ok"] is False

def test_run_tool_ok(monkeypatch):
    def fake_run(*a, **k):
        return subprocess.CompletedProcess(args=[],returncode=0,stdout="backend-1 | hello")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result=agent.run_tool("compose_logs", '{"service": "backend", "tail": 5}')
    assert result["ok"] is True
    assert result["lines"] == ["backend-1 | hello"]