import sys
import unittest
from unittest.mock import patch
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from streamlit.testing.v1 import AppTest
import agents
import lab


class Workflows(unittest.TestCase):
    def test_graph_matches_cases(self):
        graph = agents.build()
        for name, fn in lab.CASES.items():
            state = graph.invoke({"route": name})
            self.assertEqual(state["result"], fn())
            self.assertEqual(state["trace"][-1], "review")

    def test_model_route(self):
        with patch("agents.choose", side_effect=["finance", "cash_change"]):
            state = agents.build().invoke({"model": "mock", "question": "Cash flow?"})
            self.assertEqual(state["explanation"], "cash_change: -22")

    def test_invalid_output(self):
        with patch("agents.urlopen") as request:
            request.return_value.__enter__.return_value.read.return_value = b'{"response":"{}"}'
            with self.assertRaises(KeyError):
                agents.choose("mock", "question", {"finance": "cash flow"})

    def test_dashboard(self):
        app = AppTest.from_file("dashboard.py", default_timeout=30).run()
        self.assertFalse(app.exception)
        for case in lab.CASES:
            app.sidebar.radio[0].set_value(case).run()
            self.assertFalse(app.exception, case)


class Protocol(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        config = StdioServerParameters(command=sys.executable, args=["tools_server.py"])
        async with stdio_client(config) as (reader, writer):
            async with ClientSession(reader, writer) as client:
                await client.initialize()
                tools = await client.list_tools()
                self.assertEqual({t.name for t in tools.tools}, {"analyze_demo", "query_campaign"})
                for name, args in [("analyze_demo", {"case": "finance"}),
                                   ("query_campaign", {"question": "ctr by day last week"})]:
                    result = await client.call_tool(name, args)
                    self.assertFalse(result.isError, str(result.content))
