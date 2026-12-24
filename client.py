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


def indent(result) -> None:
    """Print the text of a resource read."""
    for block in result.contents:
        for line in block.text.splitlines():
            print(f"    {line}")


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

            print("\n" + "=" * 60)
            print("RESOURCES")
            print("=" * 60)

            direct = (await session.list_resources()).resources
            templated = (await session.list_resource_templates()).resourceTemplates
            for res in direct:
                print(f"  direct:    {res.uri}  - {res.description}")
            for tpl in templated:
                print(f"  templated: {tpl.uriTemplate}  - {tpl.description}")

            print("\nreading minutes://open-actions:")
            indent(await session.read_resource("minutes://open-actions"))

            print(f"\nreading minutes://meeting/{meeting_id}:")
            indent(await session.read_resource(f"minutes://meeting/{meeting_id}"))

            print("\n" + "=" * 60)
            print("PROMPT")
            print("=" * 60)

            prompts = (await session.list_prompts()).prompts
            for prompt in prompts:
                args = ", ".join(a.name for a in prompt.arguments or [])
                print(f"  {prompt.name}({args}) - {prompt.description}")

            print(f"\nrunning followup_email(meeting_id={meeting_id}):")
            result = await session.get_prompt("followup_email", {"meeting_id": str(meeting_id)})
            for message in result.messages:
                print(f"  role: {message.role}")
                for line in message.content.text.splitlines():
                    print(f"    {line}")

            print("\n" + "=" * 60)
            print("DECISION LOG (T4)")
            print("=" * 60)

            print("\nrecord_decision:")
            show(
                await session.call_tool(
                    "record_decision",
                    {"meeting_id": meeting_id, "text": "Keep the RnD store on MongoDB for now"},
                )
            )

            hits = (await session.call_tool(
                "search_decisions", {"keyword": "RnD store"}
            )).structuredContent["result"]
            decision_id = hits[0]["id"]
            print(f"\nsearch_decisions('RnD store'): {len(hits)} hit(s), newest is #{decision_id}")

            print("\nsupersede_decision (the reversal a colleague would recognise):")
            show(
                await session.call_tool(
                    "supersede_decision",
                    {
                        "decision_id": decision_id,
                        "meeting_id": meeting_id,
                        "new_text": "Move the RnD store to PostgreSQL",
                        "reason": "MongoDB kept going down in Aton DEV",
                    },
                )
            )

            print("\nsearch_decisions('RnD store') again, active only:")
            still = (await session.call_tool(
                "search_decisions", {"keyword": "RnD store", "include_superseded": False}
            )).structuredContent["result"]
            for d in still:
                print(f"    #{d['id']} [{d['status']}] {d['text']}")

            print("\nreading decisions://timeline:")
            indent(await session.read_resource("decisions://timeline"))

            print("\nrunning decision_history('RnD store'):")
            result = await session.get_prompt("decision_history", {"keyword": "RnD store"})
            for message in result.messages:
                for line in message.content.text.splitlines():
                    print(f"    {line}")


if __name__ == "__main__":
    asyncio.run(main())
