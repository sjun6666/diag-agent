import asyncio
import json
import subprocess

from mcp import Client

import mcp_server
import tools


def call(name, args):
    """不启动新进程，直接在内存里连上服务，调用一个工具。"""
    async def go():
        async with Client(mcp_server.mcp) as client:
            return await client.call_tool(name, args)
    return asyncio.run(go())


def fake_docker(monkeypatch, stdout=""):
    """换掉真实的 docker 命令。返回 calls，记下执行过哪些命令。"""
    calls = []

    def fake_run(cmd, **k):
        calls.append(cmd)
        return subprocess.CompletedProcess(args=[], returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(tools.subprocess, "run", fake_run)
    return calls


def test_mcp_list_tables(monkeypatch):
    """能通过 MCP 拿到表名。"""
    fake_docker(monkeypatch, "alembic_version\nitem\nuser\n")
    result = call("list_tables", {})
    assert result.is_error is False
    assert result.structured_content == {"ok": True, "tables": ["alembic_version", "item", "user"]}


def test_mcp_bad_service(monkeypatch):
    """不允许的服务：这一单接成了，但工具拒绝，而且一条 docker 命令都没执行。"""
    calls = fake_docker(monkeypatch)
    result = call("compose_logs", {"service": "redis"})
    # 你写三条断言：is_error、ok、calls
    assert result.is_error is False
    assert result.structured_content["ok"] is False
    assert calls==[]


def test_mcp_logs_masked(monkeypatch):
    """日志里的密码，经过 MCP 返回时也要脱敏。"""
    fake_docker(monkeypatch, "backend-1 | password=abc123\n")
    result = call("compose_logs", {"service": "backend"})
    text = json.dumps(result.structured_content)
    # 你写两条断言：ok；text 里没有 abc123
    assert "abc123" not in text
    assert result.structured_content["ok"] is True