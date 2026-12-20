import json
import os
import time
import sys
import requests
from dotenv import load_dotenv

import tools

TOOL_SPECS = [
    {"type": "function", "function": {
        "name": "compose_ps",
        "description": "查看所有容器的状态（服务名、状态、健康、退出码）。排查时先调用它。",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {
        "name": "compose_logs",
        "description": "读取某个服务最近的日志（已脱敏）。",
        "parameters": {"type": "object", "properties": {
            "service": {"type": "string", "enum": ["backend", "db", "proxy"], "description": "服务名"},
            "tail": {"type": "integer", "minimum": 1, "maximum": 200, "description": "最近多少行，默认 100"}},
            "required": ["service"]}}},
]

load_dotenv()
API_KEY = os.getenv("DEEPSEEK_API_KEY")


def call_llm(messages):
    if not API_KEY:
        raise RuntimeError("没有配置 DEEPSEEK_API_KEY")
    headers = {"Authorization": f"Bearer {API_KEY}"}
    payload = {"model": "deepseek-chat", "messages": messages, "tools": TOOL_SPECS}
    for attempt in range(3):
        try:
            response = requests.post(url="https://api.deepseek.com/chat/completions",headers=headers,json=payload,timeout=30)
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            wait = 2** attempt
            print(f"第{attempt+1}次失败（{type(e).__name__}),{wait}秒后重试")
            time.sleep(wait)
            continue
        if response.status_code >=500:
            wait = 2 ** attempt
            print(f"第 {attempt + 1} 次失败（{response.status_code}），{wait} 秒后重试")
            time.sleep(wait)
            continue

        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]
    raise RuntimeError("调用 DeepSeek 失败，已重试 3 次")
ALLOWED = {"compose_ps": tools.compose_ps,
           "compose_logs": tools.compose_logs,
           "list_tables": tools.list_tables}
MAX_STEPS = 8

def run_tool(name,arguments):
    if name not in ALLOWED:
        return {"ok": False,"error":f"不允许的工具:{name}"}
    try:
        parms = json.loads(arguments or "{}")
    except json.decoder.JSONDecodeError:
        return {"ok":False,"error":"json解码失败"}
    if type(parms) is not dict:
        return {"ok":False,"error":"parms类型出错"}
    try:
        result=ALLOWED[name](**parms)
    except TypeError as e:
        return {"ok":False,"error":f"参数错误：{e}"}
    return result
SYSTEM_PROMPT = ("你是后端故障排查助手。只能用提供的只读工具收集证据，不要猜测。"
                 "最后按这些字段输出诊断报告：症状、证据、根因、修复建议、验证方法、对应 runbook；"
                 "证据不足时，根因写“无法确定”。"
                 "只根据工具返回的证据下结论，没有证据的内容不要写。"
                 "目前没有 runbook 工具，“对应 runbook”一栏写“无”。"
                 "判断表是否存在、迁移是否执行时，调用 list_tables 查看当前状态；日志可能是历史记录，以当前状态为准。")
TOOL_SPECS = [
    {"type": "function", "function": {
        "name": "compose_ps",
        "description": "查看所有容器的状态（服务名、状态、健康、退出码）。排查时先调用它。",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {
        "name": "compose_logs",
        "description": "读取某个服务最近的日志（已脱敏）。",
        "parameters": {"type": "object", "properties": {
            "service": {"type": "string", "enum": ["backend", "db", "proxy"], "description": "服务名"},
            "tail": {"type": "integer", "minimum": 1, "maximum": 200, "description": "最近多少行，默认 100"}},
            "required": ["service"]}}},                    # ← 这一项结尾的逗号
    {"type": "function", "function": {                     # ← 新加的第 3 项从这里开始
        "name": "list_tables",
        "description": "列出数据库里当前存在的表（只读）。用来判断表是否存在、迁移是否执行过；数据库连不上时返回错误。",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
]                                                          # ← 列表在这里结束
FINAL_MSG = {"role": "assistant", "content": "根因：数据库未迁移……"}

def run_agent(symptom):
    start = time.perf_counter()
    messages = [{"role":"system","content":SYSTEM_PROMPT},
                {"role":"user","content":symptom}]
    for step in range(1,MAX_STEPS + 1):
        try:
            msg = call_llm(messages)
        except (RuntimeError,requests.RequestException,KeyError) as e:
            return {"ok": False, "report": f"模型调用失败: {e}", "steps": step,"seconds": round(time.perf_counter() - start, 2)}
        if not msg.get("tool_calls"):
            return {"ok":True,"report":msg["content"],"steps":step,"seconds": round(time.perf_counter() - start, 2)}
        messages.append(msg)
        for call in msg["tool_calls"]:
            call_id = call['id']
            name = call['function']['name']
            arguments = call["function"]["arguments"]
            result = run_tool(name, arguments)
            messages.append({"role":"tool","tool_call_id":call_id,"content":json.dumps(result,ensure_ascii=False)})
    return {"ok":False,"report":"达到最大步数，无法确定","steps":MAX_STEPS,"seconds": round(time.perf_counter() - start, 2)}

if __name__ == "__main__":
    if len(sys.argv) > 1:
        symptom = sys.argv[1]        # 空 1：命令行传进来的第 1 个参数
    else:
        symptom = "登录接口返回 500，后端健康检查正常"        # 空 2：默认症状（一个字符串）
    result = run_agent(symptom)            # 空 3：调用 Agent，把症状传进去
    print(json.dumps(result,ensure_ascii=False,indent=2))               # 空 4：用 json.dumps 打印 result，中文正常显示、缩进 2