"""Start the server over stdio with the SDK client and print its tool list."""

import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["-m", "rekordbox_xml_mcp.server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            for t in tools.tools:
                a = t.annotations
                print(f"{t.name}\treadOnlyHint={a.readOnlyHint}\tdestructiveHint={a.destructiveHint}")


asyncio.run(main())
