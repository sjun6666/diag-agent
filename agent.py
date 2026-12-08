import json

from twisted.conch.ssh.connection import messages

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

ALLOWED = {"compose_ps": tools.compose_ps, "compose_logs": tools.compose_logs}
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
                 "证据不足时，根因写“无法确定”。")
TOOL_MSG = {"role": "assistant", "content": None, "tool_calls": [
    {"id": "c1", "type": "function", "function": {"name": "compose_ps", "arguments": "{}"}}]}
FINAL_MSG = {"role": "assistant", "content": "根因：数据库未迁移……"}
def call_llm(messages):
    raise NotImplementedError("第 3 步再接 DeepSeek")

def run_agent(symptom):
    messages = [{"role":"system","content":SYSTEM_PROMPT},
                {"role":"user","content":symptom}]
    for step in range(1,MAX_STEPS + 1):
        msg = call_llm(messages)
        if not msg.get("tool_calls"):
            return {"ok":True,"report":msg["content"],"steps":step}
        messages.append(msg)
        for call in msg["tool_calls"]:
            call_id = call['id']
            name = call['function']['name']
            arguments = call["function"]["arguments"]
            result = run_tool(name, arguments)
            messages.append({"role":"tool","tool_call_id":call_id,"content":json.dumps(result,ensure_ascii=False)})
    return {"ok":False,"report":"达到最大步数，无法确定","steps":MAX_STEPS}
