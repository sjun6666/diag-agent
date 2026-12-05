import json
import subprocess
import re
TEMPLATE_DIR = r"C:\dev\full-stack-fastapi-template"


ALLOWED_SERVICES = {"backend", "db", "proxy"}   # 最小暴露：只开放诊断需要的
MAX_TAIL = 200
SECRET_PATTERN = re.compile(r"(password|passwd|secret|token|api_key)(\s*[=:]\s*)\S+", re.IGNORECASE)
def compose_ps():
    cmd = ["docker", "compose", "ps", "-a", "--format", "json"]
    try:
        r = subprocess.run(cmd, cwd=TEMPLATE_DIR, capture_output=True, text=True, timeout=10, encoding="utf-8",
                           errors="replace")
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Docker 命令超时（10 秒）"} # ok 为 False，说明超时了
    except FileNotFoundError:
        return {"ok": False, "error": "找不到 docker 命令"} # ok 为 False，说明找不到 docker 命令
    if r.returncode != 0:
        return {"ok": False, "error": r.stderr[:300]}  # ok 为 False，error 用 r.stderr 的前 300 个字符
    containers = []
    for line in r.stdout.splitlines():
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
    tail = max(1, min(tail, MAX_TAIL))
    cmd = ["docker", "compose", "logs", "--no-color", "--tail", str(tail), service]
    if service not in ALLOWED_SERVICES:
        return {"ok": False, "error": "不允许的服务:" + service}
    try:
        r = subprocess.run(cmd, cwd=TEMPLATE_DIR, capture_output=True, text=True, timeout=10, encoding="utf-8",
                           errors="replace")
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Docker 命令超时（10 秒）"}
    except FileNotFoundError:
        return {"ok": False, "error": "找不到 docker 命令"}
    if r.returncode != 0:
        return {"ok": False, "error": r.stderr[:300]}
    lines = []
    for line in r.stdout.splitlines():
        if not line.strip():
            continue
        lines.append(SECRET_PATTERN.sub(r"\1\2***", line))

    return {"ok": True, "service": service, "lines": lines}

