import asyncio
import json
import sys

from mcp import Client, StdioServerParameters


async def main():
    params = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])
    async with Client(params) as client:
        listed = await client.list_tools()
        for t in listed.tools:
            print(t.name, "-", t.description)
        result = await client.call_tool("compose_ps", {})
        print("is_error:", result.is_error)
        if result.is_error:
            print(result.content[0].text)
        print(json.dumps(result.structured_content, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())