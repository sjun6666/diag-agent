import json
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