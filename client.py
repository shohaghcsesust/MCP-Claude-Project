"""T2: a scripted MCP client that connects to the server and calls every tool.

Run it with:  uv run python client.py
"""

import asyncio
import sys

from mcp import ClientSession, StdioServerParameters, stdio_client

SERVER = StdioServerParameters(
    command=sys.executable,
    args=["server.py"],
)


def show(result) -> None:
    """Print whatever a tool returned, error or not."""
    label = "error" if result.isError else "ok"
    for block in result.content:
        text = getattr(block, "text", block)
        print(f"  [{label}] {text}")


async def main() -> None:
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            info = await session.initialize()
            print(f"Connected to {info.serverInfo.name} {info.serverInfo.version}\n")

            tools = (await session.list_tools()).tools
            print(f"{len(tools)} tools available:")
            for tool in tools:
                args = ", ".join(tool.inputSchema.get("properties", {}))
                print(f"  - {tool.name}({args}): {(tool.description or '').strip()}")
            print()

            print("add_minutes:")
            show(
                await session.call_tool(
                    "add_minutes",
                    {
                        "title": "Client smoke test",
                        "meeting_date": "2026-12-24",
                        "attendees": "Ahsan",
                        "decisions": "The scripted client can drive every tool",
                    },
                )
            )

            meetings = (await session.call_tool("list_meetings", {})).structuredContent["result"]
            meeting_id = meetings[-1]["id"]
            print(f"\nlist_meetings: {len(meetings)} meetings, newest id {meeting_id}")

            print("\nadd_action:")
            show(
                await session.call_tool(
                    "add_action",
                    {
                        "meeting_id": meeting_id,
                        "task": "Record the T2 demo",
                        "owner": "Ahsan",
                        "due_date": "2026-12-31",
                    },
                )
            )

            print("\nupdate_action_status:")
            show(
                await session.call_tool(
                    "update_action_status",
                    {"meeting_id": meeting_id, "action_id": 1, "status": "done"},
                )
            )

            print("\nerror case - add_action on a meeting that does not exist:")
            show(await session.call_tool("add_action", {"meeting_id": 999, "task": "nope"}))


if __name__ == "__main__":
    asyncio.run(main())
