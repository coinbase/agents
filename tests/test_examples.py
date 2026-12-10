import ast
import importlib.util
import json
import os
import re
import sys
import tomllib
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
IGNORED_DIRS = {"__pycache__", "node_modules", ".venv"}
FORBIDDEN_PATTERNS = (
    re.compile(r"cbhq\.net", re.IGNORECASE),
    re.compile(r"coinbase\.ghe\.com", re.IGNORECASE),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"organizations/[0-9a-f-]+/apiKeys/", re.IGNORECASE),
    re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b"),
)


def load_coinbase_mcp_helper():
    spec = importlib.util.spec_from_file_location(
        "examples_coinbase_mcp", EXAMPLES / "python/coinbase_mcp.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class ExamplesTests(unittest.TestCase):
    def test_python_examples_parse_cleanly(self):
        py_files = sorted((EXAMPLES / "python").glob("*.py"))
        expected = {
            "anthropic_agent.py",
            "coinbase_mcp.py",
            "langgraph_agent.py",
            "openai_agents.py",
        }
        self.assertEqual({p.name for p in py_files}, expected)
        for path in py_files:
            with self.subTest(path=path.name):
                ast.parse(path.read_text(), filename=str(path))

    def test_python_helper_builds_stdio_and_http_configs_without_external_deps(self):
        helper = load_coinbase_mcp_helper()
        with patch.dict(os.environ, {}, clear=True):
            stdio = helper.coinbase_mcp_server_params()
            self.assertEqual(
                (stdio.mode, stdio.command, stdio.args), ("stdio", "coinbase", ("mcp",))
            )
            self.assertEqual(stdio.env["COINBASE_NO_HISTORY"], "1")
            self.assertEqual(stdio.to_claude_mcp_server()["args"], ["mcp"])
            self.assertEqual(stdio.to_langchain_mcp_server()["transport"], "stdio")

        http_env = {
            "COINBASE_MCP_URL": "https://agents.coinbase.com/mcp",
            "COINBASE_MCP_ACCESS_TOKEN": "test-token-value",
        }
        with patch.dict(os.environ, http_env, clear=True):
            http = helper.coinbase_mcp_server_params()
            self.assertEqual(
                (http.mode, http.url), ("http", "https://agents.coinbase.com/mcp")
            )
            self.assertEqual(http.headers["Authorization"], "Bearer test-token-value")
            self.assertEqual(http.to_claude_mcp_server()["type"], "http")
            self.assertEqual(
                http.to_langchain_mcp_server()["transport"], "streamable_http"
            )

        with self.assertRaises(ValueError):
            helper.coinbase_mcp_server_params(url="http://example.com/mcp")

        first_id, second_id = helper.new_client_order_id(), helper.new_client_order_id()
        self.assertNotEqual(first_id, second_id)
        self.assertEqual(uuid.UUID(first_id).version, 4)
        self.assertFalse(helper.is_write_tool("coinbase_orders_preview"))
        self.assertTrue(helper.is_write_tool("coinbase_orders_create"))

    def test_example_json_and_toml_files_parse_cleanly(self):
        json_files = sorted(EXAMPLES.rglob("*.json"))
        toml_files = sorted(EXAMPLES.rglob("*.toml"))
        self.assertTrue(json_files and toml_files)
        for path in json_files:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIsInstance(json.loads(path.read_text()), dict)
        for path in toml_files:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIn("project", tomllib.loads(path.read_text()))

    def test_examples_have_no_internal_urls_secrets_or_broken_readme_links(self):
        self.assertIn("](examples/README.md)", (ROOT / "README.md").read_text())
        for path in sorted(EXAMPLES.rglob("*")):
            if not path.is_file() or IGNORED_DIRS.intersection(path.parts):
                continue
            text = path.read_text()
            with self.subTest(path=str(path.relative_to(ROOT))):
                for pattern in FORBIDDEN_PATTERNS:
                    self.assertNotRegex(text, pattern)
                self.assertNotRegex(text, r"https://agents\.coinbase\.com(?!/mcp\b)")
        for readme in sorted(EXAMPLES.rglob("README.md")):
            for raw in re.findall(r"\]\(([^)]+)\)", readme.read_text()):
                target = raw.split("#", 1)[0]
                if not target or "://" in target or target.startswith("mailto:"):
                    continue
                resolved = (readme.parent / target).resolve()
                with self.subTest(readme=str(readme.relative_to(ROOT)), link=raw):
                    self.assertTrue(resolved.is_relative_to(ROOT) and resolved.exists())

    def test_starter_scripts_enforce_preview_approval_and_idempotency(self):
        scripts = (
            "typescript/openai-agents.ts",
            "typescript/vercel-ai.ts",
            "python/openai_agents.py",
            "python/anthropic_agent.py",
            "python/langgraph_agent.py",
        )
        for rel in scripts:
            text = (EXAMPLES / rel).read_text()
            with self.subTest(path=rel):
                for marker in (
                    "client_order_id",
                    "coinbase_orders_create",
                    "coinbase_orders_get",
                ):
                    self.assertIn(marker, text)
                self.assertRegex(text, r"confirmLiveOrder|confirm_live_order")
                self.assertRegex(text, r"randomUUID|new_client_order_id")


if __name__ == "__main__":
    unittest.main()
