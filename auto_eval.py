import subprocess
import time
import json
import requests
import os
import agent
import tools
import sys
LOGIN_URL = "http://localhost:8000/api/v1/login/access-token"
SYMPTOM = "登录接口返回 500，后端健康检查正常"


def compose(*args):
    """运行 docker compose 命令，成功返回 True，失败返回 False。"""
    try:
        r = subprocess.run(["docker", "compose", *args], cwd=tools.template_dir(), capture_output=True,
                           text=True, timeout=300, encoding="utf-8", errors="replace")
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False
    return r.returncode == 0


def login_status():
    """用错误密码登录一次，返回状态码；连不上或超时，返回 None。"""
    try:
        data = {"username": "eval@example.com", "password": "wrong-password"}
        r = requests.post(LOGIN_URL, data=data,timeout=10)
    except requests.RequestException:
        return None
    return r.status_code


def wait_for_status(expected, timeout=60, interval=2):
    """每隔 interval 秒登录一次，等到 expected 就返回；最多等 timeout 秒，返回最后一次的状态码。"""
    times=time.monotonic() +timeout
    status = None
    while time.monotonic() < times:
        status = login_status()
        if status == expected:
            return status
        time.sleep(interval)
    return status
def run_round(round_no):
    """跑一轮 F3，返回这一轮的记录。"""
    record = {"round": round_no, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
              "baseline": None, "fault": None, "result": None,
              "recovered": None, "stop_reason": None,"valid": False}
    # ⓪ 重建容器
    compose("up", "-d", "--force-recreate", "db", "backend")
    compose("up", "-d", "--force-recreate", "proxy")
    record["baseline"] = wait_for_status(400)
    # ① 等 400，存进 record["baseline"]
    if record["baseline"]==400:
        record["baseline"] = 400
    #    不是 400：stop_reason 写“基线不正常”，直接返回 record
    else:
        record["stop_reason"] = "基线不正常"
        return record
    try:
        print("基线状态码:",record["baseline"])
    # ② 停库。命令失败：raise RuntimeError("停库命令失败")
        if not compose("stop", "db"):
            raise RuntimeError("停库命令失败")

    # ③ 等 500，存进 record["fault"]。不是 500：raise RuntimeError("停库后没有出现 500")
        record["fault"] = wait_for_status(500)
        print("停库状态码:",record["fault"])
        if record["fault"] == 500:
            record["fault"] = 500
        else:
            raise RuntimeError("停库后没有出现500")
    # ④ 运行 agent.run_agent(SYMPTOM)，存进 record["result"]
        results = agent.run_agent(SYMPTOM)
        record["result"] = results
        e_type = results.get("error_type")
        print("agent跑完了")
        if e_type == "model_error":
            record["valid"] = False
        else:
            record["valid"] = True

    except Exception as e:
        record["stop_reason"] = str(e)

    # 中间哪一步出错：把 str(e) 存进 stop_reason
    finally:
        # ⑥ 启动数据库
        compose("start", "db")
        # ⑦ 等 400，record["recovered"] 存 True 或 False
        record["recovered"] = wait_for_status(400)
        if record["recovered"] == 400:
            record["recovered"] = True
            print("恢复成功")
        else:
            record["recovered"] = False
            print("恢复失败")

    return record
def save_record(record):
    """把一轮的记录存成 JSON 文件，返回文件路径。"""
    os.makedirs("eval_runs", exist_ok=True)
    file_name = "F3-" + record["time"] + ".json"
    file_name = file_name.replace(":", "")      # 要用 = 接住
    file_name = file_name.replace(" ", "-")
    path = os.path.join("eval_runs", file_name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    return path


if __name__ == "__main__":
    if len(sys.argv) > 1:
        round_no = int(sys.argv[1])
    else:
        round_no = 1
    record = run_round(round_no)
    if record["result"]:
        print(record["result"]["report"])
    else:
        print("没有报告：", record["stop_reason"])
    print("已保存：", save_record(record))