import asyncio
import json
import sys

from mcp import Client, StdioServerParameters

CALLS = [
    ("compose_ps", {}),
    ("compose_logs", {"service": "backend", "tail": 5}),
    ("list_tables", {}),
    ("compose_logs", {"service": "redis"}),     # 故意写一个不允许的服务
]
async def main():
    params = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])
    async with Client(params) as client:
        listed = await client.list_tools()
        for t in listed.tools:
            print(t.name, "-", t.description)
        for name, args in CALLS:
            result = await client.call_tool(name, args)
            print("---", name, args)
            print("is_error:", result.is_error)
            if result.is_error:
                print(result.content[0].text)
            print(json.dumps(result.structured_content, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())