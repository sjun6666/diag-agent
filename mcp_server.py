from typing import Any

from mcp.server import MCPServer

import tools

mcp = MCPServer("diag-agent")


@mcp.tool()
def compose_ps() -> dict[str, Any]:
    """查看所有容器的状态（服务名、状态、健康、退出码）。排查时先调用它。"""

    return tools.compose_ps()


if __name__ == "__main__":
    mcp.run()