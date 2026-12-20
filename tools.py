import json
import os
import subprocess
import re
DEFAULT_TEMPLATE_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "full-stack-fastapi-template")
)


def template_dir():
    # 先读环境变量 TEMPLATE_DIR；没配置时，默认模板项目和本项目在同一个上级目录下
    return os.getenv("TEMPLATE_DIR", DEFAULT_TEMPLATE_DIR)
LIST_TABLES_SQL = "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
# 命令：["docker", "compose", "exec", "-T", "db", "psql", "-U", "postgres", "-d", "app", "-t", "-A", "-c", LIST_TABLES_SQL]
ALLOWED_SERVICES = {"backend", "db", "proxy"}   # 最小暴露：只开放诊断需要的
MAX_TAIL = 200
SECRET_PATTERN = re.compile(r"(password|passwd|secret|token|api_key)(\s*[=:]\s*)\S+", re.IGNORECASE)
VALUE_PATTERN = re.compile(r'(value of [\w ]+? is )"[^"]*"', re.IGNORECASE)


def list_tables():

    cmd=["docker", "compose", "exec", "-T", "db", "psql", "-U", "postgres", "-d", "app", "-t", "-A", "-c", LIST_TABLES_SQL]
    result=_run(cmd)
    if not result["ok"]:
        return result
    else:
        tables = [line.strip() for line in result["stdout"].splitlines() if line.strip()]
    return {"ok": True, "tables": tables}

def _run(cmd):
    try:
        r = subprocess.run(cmd, cwd=template_dir(), capture_output=True, text=True, timeout=10, encoding="utf-8",
                           errors="replace")
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Docker 命令超时（10 秒）"}
    except FileNotFoundError:
        return {"ok": False, "error": "找不到 docker 命令"}
    if r.returncode != 0:
        return {"ok": False, "error": r.stderr[:300]}

    return {"ok": True, "stdout": r.stdout}


def compose_ps():
    cmd = ["docker", "compose", "ps", "-a", "--format", "json"]
    res=_run(cmd)
    if not res["ok"]:
        return res
    containers = []
    for line in res["stdout"].splitlines():
        if not line.strip():
            continue
        json_data = json.loads(line)
        # 2. json.loads(line) 得到一个字典
        service = json_data["Service"]
        state = json_data["State"]
        health = json_data["Health"]
        exit_code = json_data["ExitCode"]
        # 3. 只挑 Service、State、Health、ExitCode 这 4 个字段，
        containers.append({
            "service": service,
            "state": state,
            "health": health,
            "exit_code": exit_code,
        })
        #    改成 service、state、health、exit_code，放进 containers

    return {"ok": True, "containers": containers}
def compose_logs(service,tail=100):
    if not isinstance(service, str):
        return {"ok": False, "error": "service 必须是字符串"}
    try:
        tail = int(tail)
    except (TypeError, ValueError):
        return {"ok": False,"error":"tail必须是整数"}
    tail = max(1, min(tail, MAX_TAIL))
    cmd = ["docker", "compose", "logs", "--no-color", "--tail", str(tail), service]
    if service not in ALLOWED_SERVICES:
        return {"ok": False, "error": "不允许的服务:" + service}
    res=_run(cmd)
    if not res["ok"]:
        return res
    lines = []

    for line in res["stdout"].splitlines():
        if not line.strip():
            continue
        line = SECRET_PATTERN.sub(r"\1\2***", line)
        line = VALUE_PATTERN.sub(r'\1"***"', line)
        lines.append(line)

    return {"ok": True, "service": service, "lines": lines}

