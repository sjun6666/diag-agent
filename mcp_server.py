from typing import Any

from mcp.server import MCPServer

import tools

mcp = MCPServer("diag-agent")


@mcp.tool()
def compose_ps() -> dict[str, Any]:
    """查看所有容器的状态（服务名、状态、健康、退出码）。排查时先调用它。"""

    return tools.compose_ps()
@mcp.tool()
def compose_logs(service: str, tail: int = 100) -> dict[str, Any]:
    """读取某个服务最近的日志（已脱敏）。service 只能是 backend、db、proxy；tail 是行数，最多 200。"""
    return tools.compose_logs(service, tail)
@mcp.tool()

def list_tables() -> dict[str, Any]:
    """列出数据库里现在有哪些表（只读）。用来判断表在不在、迁移有没有执行过。"""
    return tools.list_tables()

if __name__ == "__main__":
    mcp.run()