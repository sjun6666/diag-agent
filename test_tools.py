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
TOOL_MSG = {"role": "assistant", "content": None, "tool_calls": [
    {"id": "c1", "type": "function", "function": {"name": "compose_ps", "arguments": "{}"}}]}
FINAL_MSG = {"role": "assistant", "content": "根因：数据库未迁移……"}
BAD_TOOL_MSG = {"role": "assistant", "content": None, "tool_calls": [
    {"id": "c1", "type": "function", "function": {"name": "rm_rf", "arguments": "{}"}}]}
def test_agent_two_steps(monkeypatch):
    script = [TOOL_MSG, FINAL_MSG]              # 假模型的剧本：第 1 次要求调工具，第 2 次给结论
    def fake_llm(messages):
        return script.pop(0)                    # 每被调用一次，就按顺序取出一条
    monkeypatch.setattr(agent, "call_llm", fake_llm)

    def fake_run(*a, **k):                      # compose_ps 也不能真的去调 docker
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout=LINE_BACKEND + "\n", stderr="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)

    result = agent.run_agent("登录返回 500")    # 执行

    assert result["ok"] is True
    assert result["steps"] == 2
    assert "根因" in result["report"]
    assert "seconds" in result
    assert len(result["trace"])==1
    assert result["trace"][0]["tool"] == "compose_ps"

def test_agent_max_step(monkeypatch):
    def fake_llm(messages):
        return TOOL_MSG
    monkeypatch.setattr(agent, "call_llm", fake_llm)
    def fake_tool(*a, **k):
        return {"ok": True}
    monkeypatch.setattr(agent, "run_tool", fake_tool)
    result = agent.run_agent("登录返回500")
    assert result["ok"] is False
    assert result["steps"] == agent.MAX_STEPS
    assert result["error_type"]=="max_steps"

def test_agent_bad_tool(monkeypatch):
    script = [BAD_TOOL_MSG, FINAL_MSG]
    seen = []
    def fake_llm(messages):
        seen.append(list(messages))
        return script.pop(0)
    monkeypatch.setattr(agent, "call_llm", fake_llm)
    result = agent.run_agent("登录返回500")
    assert result["ok"] is True
    assert "不允许的工具" in seen[1][-1]['content']
    assert result["trace"][0]["error_type"] == "not_allowed"
import requests
class FakeResp:
    def __init__(self, data):
        self.data = data
        self.status_code = 200
    def raise_for_status(self):
        pass
    def json(self):
        return self.data
def test_call_llm_ok(monkeypatch):
    def fake_llm(*a,**kwargs):
        return FakeResp({"choices": [{"message": FINAL_MSG}]})
    monkeypatch.setattr(agent, "API_KEY", "fake-key")
    monkeypatch.setattr(agent.requests, "post", fake_llm)

    assert agent.call_llm([]) == FINAL_MSG

def test_agent_llm_error(monkeypatch):
    def fake_llm(*a):
        raise requests.ConnectionError("断网")
    monkeypatch.setattr(agent, "call_llm", fake_llm)
    result = agent.run_agent("登录返回 500")
    assert result["ok"] is False
    assert "模型调用失败" in result["report"]
    assert result["error_type"]=="model_error"

def test_agent_error_keeps_trace(monkeypatch):
    calls=[]
    def fake_llm(*a,**kwargs):
        calls.append(1)
        if len(calls) == 1:
            return TOOL_MSG
        else:
            raise requests.ConnectionError("断网")
    monkeypatch.setattr(agent, "call_llm", fake_llm)
    def fake_run(*a, **k):                      # compose_ps 也不能真的去调 docker
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout=LINE_BACKEND + "\n", stderr="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result=agent.run_agent("登录返回500")
    assert result["ok"] is False
    assert result["steps"] == 2
    assert len(result["trace"])==1
    assert result["trace"][0]["tool"] == "compose_ps"


def test_logs_redact_value(monkeypatch):
    calls = []

    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout='backend-1  | UserWarning: The value of SECRET_KEY is "fake-secret-123", for security, please change it', stderr="")

    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.compose_logs("backend", 100)  # Act
    assert "fake-secret-123" not in result["lines"][0]
    assert "***" in result["lines"][0]
def test_list_tables_ok(monkeypatch):
    calls = []
    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="alembic_version\nitem\nuser\n",
                                           stderr="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.list_tables()
    assert result["tables"] == ["alembic_version", "item", "user"]
    assert tools.LIST_TABLES_SQL in calls[0]

def test_list_tables_empty(monkeypatch):
    calls = []
    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0,
                                           stdout="",
                                           stderr="")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.list_tables()
    assert result["tables"] == []
    assert result["ok"] is True

def test_list_tables_db_down(monkeypatch):
    calls = []

    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=2,
                                           stdout="",
                                           stderr="psql: error: connection to server failed")
    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    result = tools.list_tables()
    assert result['ok'] is False
    assert "connection" in result["error"]
def test_tools_registered():
    names = [t["function"]["name"] for t in agent.TOOL_SPECS]
    assert set(names) == set(agent.ALLOWED)

def test_compose_logs_masks_multi_word_value(monkeypatch):
    line = ('backend-1  | /app/app/core/config.py:75: UserWarning: '
            'The value of DATABASE_URL password is "fake-pw-123", for security, please change it')

    class FakeCompleted:
        returncode = 0
        stdout = line + "\n"
        stderr = ""

    monkeypatch.setattr(tools.subprocess, "run", lambda *args, **kwargs: FakeCompleted())
    result = tools.compose_logs("backend", 10)
    assert "fake-pw-123" not in str(result)
    assert '"***"' in str(result)


def test_call_llm_retry_then_ok(monkeypatch):
    calls = []
    def fake_llm(url,**kwargs):
        calls.append(url)
        if len(calls) == 1:
            raise requests.exceptions.ConnectionError("boom")
        return FakeResp({"choices": [{"message": FINAL_MSG}]})
    waits = []
    monkeypatch.setattr(agent.time, "sleep", lambda s: waits.append(s))
    monkeypatch.setattr(agent, "API_KEY", "fake-key")
    monkeypatch.setattr(agent.requests, "post", fake_llm)
    assert agent.call_llm([]) == FINAL_MSG
    assert waits == [1]
    assert len(calls) == 2

def test_call_llm_payload(monkeypatch):
    sent={}
    def post(*args, **kwargs):
        sent.update(kwargs["json"])
        return FakeResp({"choices": [{"message": FINAL_MSG}]})
    monkeypatch.setattr(agent, "API_KEY", "fake-key")
    monkeypatch.setattr(agent.requests, "post", post)
    agent.call_llm([])
    assert sent['model'] == agent.MODEL
    assert sent['thinking'] == {"type": "disabled"}

