import auto_eval


def fake_env(monkeypatch, statuses, agent_result=None):
    """换掉真实的 docker、登录和 Agent。返回 calls，按顺序记下执行过什么。"""
    calls = []
    codes = iter(statuses)

    def fake_compose(*args):
        calls.append(" ".join(args))
        return True

    def fake_wait(expected, timeout=60, interval=2):
        return next(codes)

    def fake_agent(symptom):
        calls.append("run_agent")
        return agent_result

    monkeypatch.setattr(auto_eval, "compose", fake_compose)
    monkeypatch.setattr(auto_eval, "wait_for_status", fake_wait)
    monkeypatch.setattr(auto_eval.agent, "run_agent", fake_agent)
    return calls


def test_normal(monkeypatch):
    """一切正常：停库、跑 Agent、恢复，各执行一次。"""
    calls = fake_env(monkeypatch, [400, 500, 400], {"ok": True, "report": "db 容器已停止"})
    record = auto_eval.run_round(1)
    assert calls[2:] == ["stop db", "run_agent", "start db"]   # 前两条是重建容器，跳过
    assert record["recovered"] is True
    assert record["stop_reason"] is None


def test_baseline_bad(monkeypatch):
    """基线就不正常：不能停库，也不用恢复。"""
    calls = fake_env(monkeypatch, [None])
    record = auto_eval.run_round(1)
    # 你写两条断言：calls[2:]、stop_reason
    assert calls[2:] == []
    assert record["stop_reason"] =="基线不正常"


def test_fault_timeout(monkeypatch):
    """停库后登录一直超时，等不到 500：不跑 Agent，但一定要恢复。"""
    calls = fake_env(monkeypatch, [400, None, 400])
    record = auto_eval.run_round(1)
    # 你写三条断言：calls[2:]、recovered、stop_reason
    assert calls[2:] == ["stop db", "start db"]
    assert record["recovered"] is True
    assert record["stop_reason"] == "停库后没有出现500"


def test_recover_fail(monkeypatch):
    """Agent 跑完了，但恢复后一直等不到 400。"""
    calls = fake_env(monkeypatch, [400, 500, None], {"ok": True, "report": "db 容器已停止"})
    record = auto_eval.run_round(1)
    # 你写三条断言：calls[2:]、result 还在（不是 None）、recovered
    assert calls[2:] == ["stop db", "run_agent", "start db"]
    assert record["result"] is not None
    assert record["recovered"] is False

def test_network_error(monkeypatch):
    calls = fake_env(monkeypatch, [400, 500, 400], {"ok": False, "report": "模型调用失败", "error_type": "model_error"})
    record = auto_eval.run_round(1)
    assert calls[2:] == ["stop db", "run_agent", "start db"]  # 前两条是重建容器，跳过
    assert record["valid"] is False
    assert record["recovered"] is True


def test_save_record(monkeypatch, tmp_path):
    """存一条记录：文件名里没有冒号和空格，中文能原样读出来。"""
    monkeypatch.chdir(tmp_path)          # 换到临时文件夹，不弄脏项目
    path = auto_eval.save_record({"time": "2027-01-02 14:20:33", "report": "数据库停了"})
    with open(path, encoding="utf-8") as f:
        text = f.read()
    assert ":" not in path
    assert " " not in path
    assert "数据库停了" in text