import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "build_distributions", ROOT / "scripts/build-distributions.py"
)
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.chatgpt = self.root / "chatgpt"
        builder.build_chatgpt(self.chatgpt)
        self.version = builder.load_json(self.chatgpt / "plugin.json")["version"]

    def update_interface(self, field, value):
        path = self.chatgpt / "plugin.json"
        manifest = builder.load_json(path)
        interface = manifest["extensions"]["com.openai"]["interface"]
        if value is None:
            interface.pop(field, None)
        else:
            interface[field] = value
        path.write_text(json.dumps(manifest))

    def test_chatgpt_listing_metadata(self):
        builder.validate_chatgpt(self.chatgpt, self.version)
        manifest = builder.load_json(self.chatgpt / "plugin.json")
        openai = manifest["extensions"]["com.openai"]
        interface = openai["interface"]
        self.assertNotIn("publication", interface)
        self.assertNotIn("publication", openai)
        self.assertEqual(interface["category"], "Finance")
        expected = {
            "websiteURL": "https://www.coinbase.com",
            "supportURL": "https://help.coinbase.com/en",
            "privacyPolicyURL": "https://www.coinbase.com/legal/privacy",
            "termsOfServiceURL": (
                "https://www.coinbase.com/legal/user_agreement/united_states"
            ),
        }
        for field, value in expected.items():
            self.assertEqual(interface[field], value)

    def test_chatgpt_accepts_optional_publication_countries(self):
        path = self.chatgpt / "plugin.json"
        manifest = builder.load_json(path)
        manifest["extensions"]["com.openai"]["publication"] = {
            "countries": ["CA", "US"]
        }
        path.write_text(json.dumps(manifest))
        builder.validate_chatgpt(self.chatgpt, self.version)

    def test_chatgpt_rejects_invalid_publication_countries(self):
        path = self.chatgpt / "plugin.json"
        base = builder.load_json(path)
        for publication in (
            None,
            {},
            {"countries": []},
            {"countries": ["us"]},
            {"countries": ["USA"]},
        ):
            with self.subTest(publication=publication):
                manifest = json.loads(json.dumps(base))
                manifest["extensions"]["com.openai"]["publication"] = publication
                path.write_text(json.dumps(manifest))
                with self.assertRaisesRegex(ValueError, "publication\\.countries"):
                    builder.validate_chatgpt(self.chatgpt, self.version)
        nested = json.loads(json.dumps(base))
        nested["extensions"]["com.openai"]["interface"]["publication"] = {
            "countries": ["US"]
        }
        path.write_text(json.dumps(nested))
        with self.assertRaisesRegex(ValueError, "not interface"):
            builder.validate_chatgpt(self.chatgpt, self.version)

    def test_chatgpt_listing_describes_only_remote_mcp(self):
        manifest = builder.load_json(self.chatgpt / "plugin.json")
        interface = manifest["extensions"]["com.openai"]["interface"]
        for text in (
            manifest["description"],
            interface["shortDescription"],
            interface["longDescription"],
            *manifest["keywords"],
        ):
            self.assertNotRegex(text.lower(), r"\b(cli|local|shell)\b")
        self.assertIn("remote MCP", manifest["description"])
        self.assertIn("remote MCP", interface["longDescription"])
        self.assertIn("OAuth", interface["longDescription"])

    def test_existing_distributions_keep_portable_metadata_and_icon(self):
        portable = self.root / "portable"
        codex = self.root / "codex"
        builder.build_portable(portable)
        builder.build_codex(codex, portable)
        for package in (portable, codex / "plugins/coinbase"):
            self.assertEqual(
                (package / "plugin.json").read_bytes(),
                (ROOT / "src/plugins/portable/plugin.json").read_bytes(),
            )
            self.assertEqual(
                (package / "com.openai/assets/coinbase.svg").read_bytes(),
                (ROOT / "assets/coinbase.svg").read_bytes(),
            )
            interface = builder.load_json(package / "plugin.json")["extensions"][
                "com.openai"
            ]["interface"]
            self.assertNotIn("supportURL", interface)
            self.assertNotIn("privacyPolicyURL", interface)
            self.assertNotIn("termsOfServiceURL", interface)
            self.assertEqual(
                (package / "mcp.json").read_bytes(),
                (ROOT / "src/plugins/portable/mcp.json").read_bytes(),
            )

    def expected_packaged_skills(self):
        skills = [
            ROOT / "skills/coinbase",
            ROOT / "skills/coinbase-cli",
            ROOT / "skills/coinbase-mcp",
        ]
        return {
            Path(skill.name) / path.relative_to(skill): path.read_bytes()
            for skill in skills
            for path in skill.rglob("*")
            if path.is_file()
        }

    def test_source_router_and_readme_list_products_not_capability_skills(self):
        router = ROOT / "skills/coinbase/SKILL.md"
        self.assertIn("name: coinbase\n", router.read_text())
        for document in (router, ROOT / "README.md"):
            text = document.read_text()
            self.assertIn("| Product |", text)
            for product in ("coinbase-cli", "coinbase-mcp"):
                self.assertIn(f"{product}/SKILL.md", text)
                self.assertNotIn(f"{product}/{product}/", text)
                self.assertNotIn(f"{product}-trading/SKILL.md", text)
        for product in ("coinbase-cli", "coinbase-mcp"):
            entry = ROOT / "skills" / product / "SKILL.md"
            self.assertIn(f"name: {product}\n", entry.read_text())
            self.assertIn("](references/trading.md)", entry.read_text())
        builder.validate_links(ROOT)

    def test_chatgpt_uses_channel_mcp_endpoint(self):
        config = builder.load_json(self.chatgpt / "mcp.json")
        self.assertEqual(
            config["mcpServers"],
            {
                "coinbase": {
                    "type": "streamable-http",
                    "url": "https://agents.coinbase.com/mcp/chatgpt",
                }
            },
        )

    def test_chatgpt_rejects_other_mcp_endpoints(self):
        path = self.chatgpt / "mcp.json"
        config = builder.load_json(path)
        for url in (
            "https://agents.coinbase.com/mcp",
            "https://example.com/mcp/chatgpt",
        ):
            with self.subTest(url=url):
                config["mcpServers"]["coinbase"]["url"] = url
                path.write_text(json.dumps(config))
                with self.assertRaisesRegex(ValueError, "MCP server"):
                    builder.validate_chatgpt(self.chatgpt, self.version)

    def test_chatgpt_reuses_canonical_skills(self):
        omitted = {Path(name) for name in builder.CHATGPT_OMITTED_SKILL_FILES}
        expected = {
            path: builder.distribution_text(content.decode(), "chatgpt").encode()
            for path, content in self.expected_packaged_skills().items()
            if path.parts[0] in {"coinbase", "coinbase-mcp"} and path not in omitted
        }
        actual = {
            path.relative_to(self.chatgpt / "skills"): path.read_bytes()
            for path in (self.chatgpt / "skills").rglob("*")
            if path.is_file()
        }
        self.assertEqual(actual, expected)

    def test_chatgpt_package_omits_cli_options_and_x402(self):
        builder.validate_chatgpt(self.chatgpt, self.version)
        mcp = (self.chatgpt / "skills/coinbase-mcp/SKILL.md").read_text()
        self.assertIn("- [Trading](references/trading.md):", mcp)
        skills = self.chatgpt / "skills"
        self.assertEqual(
            {path.name for path in skills.iterdir()}, {"coinbase", "coinbase-mcp"}
        )
        self.assertFalse((skills / "coinbase-mcp/references/x402.md").exists())
        self.assertFalse((skills / "coinbase-mcp/references/options.md").exists())
        self.assertIn("[Prediction markets](references/prediction-markets.md)", mcp)
        self.assertTrue(
            (skills / "coinbase-mcp/references/prediction-markets.md").is_file()
        )
        for path in self.chatgpt.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".json"}:
                with self.subTest(path=path):
                    text = path.read_text()
                    self.assertNotIn("x402", text.lower())
                    self.assertNotIn("GLOBAL_OPTIONS", text)
                    self.assertNotIn("options.md", text)
                    self.assertNotIn("coinbase-cli/", text)
                    self.assertNotIn("omit: chatgpt", text)

    def test_portable_and_codex_preserve_flat_skill_layout(self):
        portable = self.root / "portable"
        codex = self.root / "codex"
        builder.build_portable(portable)
        builder.build_codex(codex, portable)
        expected = self.expected_packaged_skills()
        for package in (portable, codex / "plugins/coinbase"):
            with self.subTest(package=package):
                builder.validate_skills(package)
                builder.validate_links(package)
                actual = {
                    path.relative_to(package / "skills"): path.read_bytes()
                    for path in (package / "skills").rglob("*")
                    if path.is_file()
                }
                self.assertEqual(actual, expected)
                self.assertTrue((package / "skills/coinbase/SKILL.md").is_file())
                self.assertEqual(
                    {path.parts[0] for path in actual if path.name == "SKILL.md"},
                    {"coinbase", "coinbase-cli", "coinbase-mcp"},
                )
                references = {path for path in actual if "references" in path.parts}
                self.assertEqual(len(references), 17)
                router = (package / "skills/coinbase/SKILL.md").read_text()
                for product in ("coinbase-cli", "coinbase-mcp"):
                    self.assertTrue(
                        (package / "skills" / product / "SKILL.md").is_file()
                    )
                    self.assertIn(f"](../{product}/SKILL.md)", router)
                self.assertTrue(all(path.suffix == ".md" for path in actual))
                mcp = (package / "skills/coinbase-mcp/SKILL.md").read_text()
                self.assertIn("- [Trading](references/trading.md):", mcp)
                self.assertIn("- [x402 research](references/x402.md):", mcp)
                self.assertIn("- [Options](references/options.md):", mcp)

    def test_chatgpt_icon_preserves_artwork_at_larger_dimensions(self):
        source = ET.parse(ROOT / "assets/coinbase.svg").getroot()
        icon = ET.parse(self.chatgpt / "com.openai/assets/coinbase.svg").getroot()
        self.assertEqual((icon.get("width"), icon.get("height")), ("64", "64"))
        self.assertEqual(icon.get("viewBox"), source.get("viewBox"))
        self.assertEqual(
            [element.attrib for element in icon],
            [element.attrib for element in source],
        )
        self.assertIn(
            "https://mintcdn.com/coinbase-prod/",
            (self.chatgpt / "com.openai/assets/coinbase.svg").read_text(),
        )

    def test_chatgpt_rejects_invalid_subtitle_lengths(self):
        for value in ("", "x" * 31):
            with self.subTest(value=value):
                self.update_interface("shortDescription", value)
                with self.assertRaisesRegex(ValueError, "shortDescription"):
                    builder.validate_chatgpt(self.chatgpt, self.version)

    def test_chatgpt_requires_public_https_listing_urls(self):
        for field in (
            "websiteURL",
            "supportURL",
            "privacyPolicyURL",
            "termsOfServiceURL",
        ):
            for value in (None, "http://example.com", "https://user:pass@example.com"):
                with self.subTest(field=field, value=value):
                    self.update_interface(field, value)
                    with self.assertRaisesRegex(ValueError, field):
                        builder.validate_chatgpt(self.chatgpt, self.version)
                    self.update_interface(field, "https://example.com")

    def test_chatgpt_rejects_incorrect_icon_dimensions(self):
        path = self.chatgpt / "com.openai/assets/coinbase.svg"
        icon = ET.parse(path)
        icon.getroot().set("width", "32")
        icon.write(path, encoding="unicode")
        with self.assertRaisesRegex(ValueError, "dimensions"):
            builder.validate_chatgpt(self.chatgpt, self.version)

    def test_chatgpt_requires_matching_version(self):
        with self.assertRaisesRegex(ValueError, "identity"):
            builder.validate_chatgpt(self.chatgpt, "99.0.0")

    def test_claude_plugin_directory_is_valid_and_mcp_only(self):
        plugin = builder.CLAUDE_PLUGIN_ROOT
        builder.validate_claude(plugin, self.version)
        self.assertEqual(
            {path.name for path in (plugin / "skills").iterdir()},
            {"coinbase", "coinbase-mcp"},
        )
        manifest = builder.load_json(plugin / ".claude-plugin/plugin.json")
        self.assertEqual(
            manifest["mcpServers"]["coinbase"]["url"],
            builder.EXPECTED_CLAUDE_MCP_URL,
        )
        self.assertNotIn(
            "coinbase-cli", (plugin / "skills/coinbase/SKILL.md").read_text()
        )
        self.assertEqual([p for p in plugin.rglob("*") if p.is_symlink()], [])

    def test_both_claude_packages_document_only_the_read_only_mcp_tools(self):
        claude = self.root / "claude"
        builder.build_claude(claude)
        for plugin, includes_cli in (
            (claude, True),
            (builder.CLAUDE_PLUGIN_ROOT, False),
        ):
            with self.subTest(plugin=plugin):
                builder.validate_links(plugin)
                manifest = builder.load_json(plugin / ".claude-plugin/plugin.json")
                self.assertIn("Read-only Coinbase MCP", manifest["description"])
                self.assertIn(
                    "cannot preview or place orders", (plugin / "README.md").read_text()
                )
                skills = plugin / "skills"
                router = (skills / "coinbase/SKILL.md").read_text()
                self.assertEqual(
                    (skills / "coinbase-cli/SKILL.md").is_file(), includes_cli
                )
                self.assertEqual("../coinbase-cli/SKILL.md" in router, includes_cli)
                for document in plugin.rglob("*.md"):
                    self.assertNotRegex(document.read_text(), r"(?i)wallet[- ]mcp")
                mcp = skills / "coinbase-mcp"
                self.assertEqual(list(mcp.rglob("*.md")), [mcp / "SKILL.md"])
                text = (mcp / "SKILL.md").read_text()
                self.assertIn("Claude’s Coinbase MCP connection is read-only", text)
                self.assertIn("cannot preview", text)
                self.assertIn("query each authorized Spot portfolio separately", text)
                self.assertIn("never add it to Spot totals", text)
                self.assertIn(
                    "Single-order lookup requires access to the main account", text
                )
                self.assertIn(
                    "omit `portfolio_id`, `product_id`, and `isolated` on that lookup",
                    text,
                )
                self.assertEqual(
                    set(re.findall(r"\bcoinbase_\w+\b", text)),
                    {
                        "coinbase_agent_controls_get",
                        "coinbase_balance",
                        "coinbase_fees",
                        "coinbase_orders_fills",
                        "coinbase_orders_get",
                        "coinbase_orders_list",
                        "coinbase_portfolios_get",
                        "coinbase_portfolios_list",
                        "coinbase_products_best_bid_ask",
                        "coinbase_products_book",
                        "coinbase_products_candles",
                        "coinbase_products_get",
                        "coinbase_products_list",
                        "coinbase_products_ticker",
                        "coinbase_subaccounts_list",
                    },
                )

    def test_validate_claude_rejects_missing_files_and_symlinks(self):
        cases = [
            ("missing README", lambda root: (root / "README.md").unlink(), "README"),
            ("missing LICENSE", lambda root: (root / "LICENSE").unlink(), "LICENSE"),
            (
                "symlinked file",
                lambda root: (root / "skills/link.md").symlink_to(root / "LICENSE"),
                "symlink",
            ),
        ]
        for label, mutate, expected in cases:
            with self.subTest(case=label):
                copied = self.root / label.replace(" ", "-")
                shutil.copytree(builder.CLAUDE_PLUGIN_ROOT, copied)
                mutate(copied)
                with self.assertRaisesRegex(ValueError, expected):
                    builder.validate_claude(copied, self.version)

    def test_sync_claude_plugin_guards_unsafe_targets(self):
        cases = [
            (
                "symlinked root",
                lambda root: (
                    (self.root / "claude-symlink").symlink_to(root),
                    self.root / "claude-symlink",
                )[1],
                "regular directory",
            ),
            (
                "directory at LICENSE",
                lambda root: (
                    (root / "LICENSE").unlink(),
                    (root / "LICENSE").mkdir(),
                    root,
                )[2],
                "LICENSE",
            ),
        ]
        for label, setup_target, expected in cases:
            with self.subTest(case=label):
                copied = self.root / label.replace(" ", "-")
                shutil.copytree(builder.CLAUDE_PLUGIN_ROOT, copied)
                marker = copied / "skills/keep.txt"
                marker.write_text("keep\n")
                target = setup_target(copied)
                with self.assertRaisesRegex(ValueError, expected):
                    builder.sync_claude_plugin(target)
                self.assertTrue(marker.is_file())

    def test_claude_listing_metadata_and_icon_are_packaged(self):
        plugin = self.root / "claude"
        builder.build_claude(plugin)
        builder.validate_claude(plugin, self.version)
        manifest = builder.load_json(plugin / ".claude-plugin/plugin.json")
        self.assertEqual(
            manifest["privacyPolicyUrl"], "https://www.coinbase.com/legal/privacy"
        )
        self.assertEqual(manifest["supportUrl"], "https://help.coinbase.com/en")
        self.assertEqual(
            manifest["documentationUrl"],
            "https://docs.cdp.coinbase.com/ai-agents/coinbase-for-agents/coinbase-mcp",
        )
        self.assertEqual(
            manifest["termsOfServiceUrl"],
            "https://www.coinbase.com/legal/user_agreement/united_states",
        )
        self.assertEqual(manifest["icon"], "./.claude-plugin/icon.png")
        icon = plugin / manifest["icon"]
        self.assertEqual(
            icon.read_bytes(),
            (builder.CLAUDE_PLUGIN_ROOT / manifest["icon"]).read_bytes(),
        )
        icon.write_bytes(icon.read_bytes()[:24])
        with self.assertRaisesRegex(ValueError, "PNG end chunk"):
            builder.validate_claude(plugin, self.version)
        icon.unlink()
        with self.assertRaisesRegex(ValueError, "listing icon"):
            builder.validate_claude(plugin, self.version)

    def test_full_build_lists_and_checksums_all_four_distributions(self):
        output = self.root / "dist"
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/build-distributions.py"), str(output)],
            check=True,
        )
        site = output / "site"
        latest = builder.load_json(site / "latest.json")
        packages = site / "packages"
        for package, config_path, url in (
            ("agent-plugin", "mcp.json", "https://agents.coinbase.com/mcp"),
            (
                "claude",
                ".claude-plugin/plugin.json",
                "https://agents.coinbase.com/mcp/claude",
            ),
            ("codex", "plugins/coinbase/mcp.json", "https://agents.coinbase.com/mcp"),
            ("chatgpt", "mcp.json", "https://agents.coinbase.com/mcp/chatgpt"),
        ):
            with self.subTest(package=package):
                config = builder.load_json(
                    packages / f"coinbase-{package}-v{self.version}" / config_path
                )
                self.assertEqual(config["mcpServers"]["coinbase"]["url"], url)
        self.assertEqual(len(latest["downloads"]), 8)
        for line in (site / "downloads/SHA256SUMS").read_text().splitlines():
            digest, filename = line.split("  ")
            self.assertEqual(
                hashlib.sha256(
                    (site / "downloads" / filename).read_bytes()
                ).hexdigest(),
                digest,
            )
        name = f"coinbase-chatgpt-v{self.version}"
        self.assertIn(f"downloads/{name}.zip", latest["downloads"])
        self.assertIn(f"downloads/{name}.tar.gz", latest["downloads"])
        self.assertIn(f"{name}.zip", (site / "index.html").read_text())
        with zipfile.ZipFile(site / "downloads" / f"{name}.zip") as archive:
            self.assertIn(f"{name}/plugin.json", archive.namelist())
            self.assertIn(f"{name}/mcp.json", archive.namelist())
            self.assertIn(f"{name}/skills/coinbase/SKILL.md", archive.namelist())
            config = json.loads(archive.read(f"{name}/mcp.json"))
            self.assertEqual(
                config["mcpServers"]["coinbase"]["url"],
                "https://agents.coinbase.com/mcp/chatgpt",
            )
        with tarfile.open(site / "downloads" / f"{name}.tar.gz") as archive:
            with archive.extractfile(f"{name}/mcp.json") as config_file:
                config = json.load(config_file)
            self.assertEqual(
                config["mcpServers"]["coinbase"]["url"],
                "https://agents.coinbase.com/mcp/chatgpt",
            )


if __name__ == "__main__":
    unittest.main()
