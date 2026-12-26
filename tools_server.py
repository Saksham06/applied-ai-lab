"""Read-only MCP tools over stdio. All data are synthetic."""
from mcp.server.fastmcp import FastMCP
from analytics import ask
from lab import run

server = FastMCP("Applied AI Lab")


@server.tool()
def analyze_demo(case: str) -> dict:
    """Run campaign, finance, credit, retail, analytics or forecast for the demo data."""
    if case not in ("campaign", "finance", "credit", "retail", "analytics", "forecast"):
        raise ValueError("Unsupported case")
    return {"case": case, "result": run(case)}


@server.tool()
def query_campaign(question: str) -> dict:
    """Ask for ctr, open rate or cost per open by network or day this week or last week."""
    return ask(question)


if __name__ == "__main__":
    server.run(transport="stdio")
