#!/usr/bin/env python3

import argparse
import gzip
import hashlib
import html
import json
import re
import shutil
import stat
import sys
import tarfile
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLAUDE_PLUGIN_ROOT = ROOT / "src/plugins/claude"
COINBASE_SKILL_PRODUCTS = ("coinbase-cli", "coinbase-mcp")
CHATGPT_SKILL_PRODUCTS = ("coinbase-mcp",)
CLAUDE_SUBMISSION_SKILL_PRODUCTS = ("coinbase-mcp",)
CHATGPT_OMITTED_SKILL_FILES = (
    "coinbase-mcp/references/options.md",
    "coinbase-mcp/references/prediction-markets.md",
    "coinbase-mcp/references/x402.md",
)
CLAUDE_OMITTED_SKILL_FILES = (
    "coinbase-mcp/references/convert.md",
    "coinbase-mcp/references/equities.md",
    "coinbase-mcp/references/futures.md",
    "coinbase-mcp/references/market-data.md",
    "coinbase-mcp/references/options.md",
    "coinbase-mcp/references/portfolios.md",
    "coinbase-mcp/references/prediction-markets.md",
    "coinbase-mcp/references/trading.md",
    "coinbase-mcp/references/x402.md",
)
OMIT_MARKER = re.compile(r"<!--\s*omit:\s*([a-z0-9-]+(?:\s*,\s*[a-z0-9-]+)*)\s*-->")
EXPECTED_MCP_URL = "https://agents.coinbase.com/mcp"
EXPECTED_CLAUDE_MCP_URL = "https://agents.coinbase.com/mcp/claude"
EXPECTED_CHATGPT_MCP_URL = "https://agents.coinbase.com/mcp/chatgpt"
OUTPUT_MARKER = ".coinbase-agents-distributions"
PRERELEASE_IDENTIFIER = r"(?:0|[1-9]\d*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)"
SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    rf"(?:-{PRERELEASE_IDENTIFIER}(?:\.{PRERELEASE_IDENTIFIER})*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
PORTABLE_FIELDS = {
    "$schema",
    "name",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
    "extensions",
}


def load_json(path: Path) -> dict:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def get_single_plugin(marketplace: dict, label: str) -> dict:
    plugins = marketplace.get("plugins")
    if (
        not isinstance(plugins, list)
        or len(plugins) != 1
        or not isinstance(plugins[0], dict)
    ):
        raise ValueError(f"{label} marketplace must contain exactly one plugin")
    return plugins[0]


def copy_file(source: Path, target: Path) -> None:
    if source.is_symlink() or not source.is_file():
        raise ValueError(f"distribution source must be a regular file: {source}")
    resolved = source.resolve()
    if ROOT not in (resolved, *resolved.parents):
        raise ValueError(f"distribution source escapes the repository: {source}")
    shutil.copy2(source, target)


def copy_tree(source: Path, target: Path) -> None:
    if source.is_symlink() or not source.is_dir():
        raise ValueError(f"distribution source must be a directory: {source}")
    for path in source.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"symlink is not allowed in a distribution: {path}")
    shutil.copytree(source, target)


def distribution_text(text: str, distribution: str | None) -> str:
    """Drop lines marked `<!-- omit: <distribution> -->` for that distribution."""
    if distribution is None:
        return text
    kept = []
    for line in text.splitlines(keepends=True):
        match = OMIT_MARKER.search(line)
        if match and distribution in {
            name.strip() for name in match.group(1).split(",")
        }:
            continue
        kept.append(line)
    return "".join(kept)


def copy_skills(
    target: Path,
    products: tuple[str, ...] = COINBASE_SKILL_PRODUCTS,
    distribution: str | None = None,
    omitted_files: tuple[str, ...] = (),
) -> None:
    source_root = ROOT / "skills"
    if source_root.is_symlink() or not products:
        raise ValueError(
            "skills require a regular source directory and selected products"
        )
    router = source_root / "coinbase"
    if router.is_symlink() or not (router / "SKILL.md").is_file():
        raise ValueError(f"invalid shared router skill: {router}")
    selected = {"coinbase": router}
    for product in products:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", product):
            raise ValueError(f"invalid skill product: {product}")
        if product in selected:
            raise ValueError(f"duplicate skill selection: {product}")
        source = source_root / product
        if (
            source.is_symlink()
            or not source.is_dir()
            or not (source / "SKILL.md").is_file()
        ):
            raise ValueError(f"invalid product skill directory: {source}")
        selected[product] = source
    selected_roots = tuple(source.resolve() for source in selected.values())
    omitted = set()
    for relative in omitted_files:
        path = (source_root / relative).resolve()
        if (
            path.name == "SKILL.md"
            or not path.is_file()
            or not any(path.is_relative_to(root) for root in selected_roots)
        ):
            raise ValueError(f"invalid omitted skill file: {relative}")
        omitted.add(path)
    for source in selected.values():
        validate_selected_skill_links(source, selected_roots, distribution, omitted)
    target.mkdir(parents=True)
    for name, source in selected.items():
        copy_tree(source, target / name)
        if distribution is None:
            continue
        for path in source.rglob("*"):
            packaged = target / name / path.relative_to(source)
            if path.resolve() in omitted:
                packaged.unlink()
            elif path.suffix == ".md":
                text = path.read_text()
                rendered = distribution_text(text, distribution)
                if rendered != text:
                    packaged.write_text(rendered)


def validate_selected_skill_links(
    source: Path,
    selected_roots: tuple[Path, ...],
    distribution: str | None = None,
    omitted: set[Path] = frozenset(),
) -> None:
    for document in source.rglob("*.md"):
        if document.resolve() in omitted:
            continue
        text = distribution_text(document.read_text(), distribution)
        for raw in re.findall(r"\]\(([^)]+)\)", text):
            path = raw.split("#", 1)[0]
            if not path or "://" in path or path.startswith("mailto:"):
                continue
            resolved = (document.parent / path).resolve()
            if not any(resolved.is_relative_to(root) for root in selected_roots):
                raise ValueError(f"link outside selected skills: {document} -> {raw}")
            if resolved in omitted:
                raise ValueError(f"link to omitted skill file: {document} -> {raw}")


def copy_common(target: Path, manifest_dir: str | None = None) -> None:
    copy_file(ROOT / "LICENSE", target / "LICENSE")
    readme = ROOT / f"src/plugins/{manifest_dir}/README.md" if manifest_dir else None
    if readme is None or not readme.exists():
        readme = ROOT / "src/plugins/README.md"
    copy_file(readme, target / "README.md")


def build_portable(
    target: Path,
    manifest_dir: str = "portable",
    products: tuple[str, ...] = COINBASE_SKILL_PRODUCTS,
    distribution: str | None = None,
    omitted_files: tuple[str, ...] = (),
) -> None:
    target.mkdir(parents=True)
    copy_file(ROOT / f"src/plugins/{manifest_dir}/plugin.json", target / "plugin.json")
    copy_file(ROOT / f"src/plugins/{manifest_dir}/mcp.json", target / "mcp.json")
    copy_skills(target / "skills", products, distribution, omitted_files)
    asset_dir = target / "com.openai/assets"
    asset_dir.mkdir(parents=True)
    copy_file(ROOT / "assets/coinbase.svg", asset_dir / "coinbase.svg")
    copy_common(target, manifest_dir)


def build_chatgpt(target: Path) -> None:
    build_portable(
        target,
        "chatgpt",
        products=CHATGPT_SKILL_PRODUCTS,
        distribution="chatgpt",
        omitted_files=CHATGPT_OMITTED_SKILL_FILES,
    )
    icon_path = target / "com.openai/assets/coinbase.svg"
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    icon = ET.parse(
        icon_path, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    )
    icon.getroot().set("width", "64")
    icon.getroot().set("height", "64")
    icon.write(icon_path, encoding="unicode")


def build_claude(target: Path) -> None:
    manifest_dir = target / ".claude-plugin"
    manifest_dir.mkdir(parents=True)
    copy_file(
        ROOT / "src/plugins/claude/.claude-plugin/plugin.json",
        manifest_dir / "plugin.json",
    )
    copy_file(
        ROOT / "src/plugins/claude/.claude-plugin/marketplace.json",
        manifest_dir / "marketplace.json",
    )
    copy_file(CLAUDE_PLUGIN_ROOT / ".claude-plugin/icon.png", manifest_dir / "icon.png")
    copy_skills(
        target / "skills",
        distribution="claude",
        omitted_files=CLAUDE_OMITTED_SKILL_FILES,
    )
    copy_common(target, "claude")


def sync_claude_plugin(plugin_root: Path = CLAUDE_PLUGIN_ROOT) -> None:
    if plugin_root.is_symlink() or not plugin_root.is_dir():
        raise ValueError(
            f"Claude plugin directory must be a regular directory: {plugin_root}"
        )
    license_target = plugin_root / "LICENSE"
    if license_target.is_dir() and not license_target.is_symlink():
        raise ValueError(
            f"Claude plugin LICENSE path cannot be a directory: {license_target}"
        )
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp)
        copy_skills(
            staged / "skills",
            CLAUDE_SUBMISSION_SKILL_PRODUCTS,
            distribution="claude-submission",
            omitted_files=CLAUDE_OMITTED_SKILL_FILES,
        )
        skills_target = plugin_root / "skills"
        if skills_target.is_symlink():
            skills_target.unlink()
        elif skills_target.exists():
            shutil.rmtree(skills_target)
        shutil.copytree(staged / "skills", skills_target)
        if license_target.is_symlink():
            license_target.unlink()
        copy_file(ROOT / "LICENSE", license_target)
    version = load_json(ROOT / "src/plugins/portable/plugin.json").get("version", "")
    validate_claude(plugin_root, version)


def build_codex(target: Path, portable: Path) -> None:
    catalog_dir = target / ".agents/plugins"
    catalog_dir.mkdir(parents=True)
    copy_file(
        ROOT / "src/plugins/codex/marketplace.json",
        catalog_dir / "marketplace.json",
    )
    shutil.copytree(portable, target / "plugins/coinbase")
    copy_common(target)


def validate_skills(root: Path) -> None:
    skills = root / "skills"
    entries = sorted(skills.iterdir())
    if not entries:
        raise ValueError(f"no skills in distribution: {skills}")
    for skill in entries:
        skill_file = skill / "SKILL.md"
        if not skill.is_dir() or not skill_file.is_file():
            raise ValueError(f"invalid skill entry: {skill}")
        text = skill_file.read_text()
        match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
        if not match:
            raise ValueError(f"invalid frontmatter: {skill_file}")
        fields = dict(
            line.split(":", 1) for line in match.group(1).splitlines() if ":" in line
        )
        name = fields.get("name", "").strip()
        description = fields.get("description", "").strip()
        if name != skill.name or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            raise ValueError(f"invalid skill name: {skill_file}")
        if not 1 <= len(description) <= 1024:
            raise ValueError(f"invalid skill description: {skill_file}")


def validate_links(root: Path) -> None:
    for document in root.rglob("*.md"):
        for raw_target in re.findall(r"\]\(([^)]+)\)", document.read_text()):
            target = raw_target.split("#", 1)[0]
            if not target or "://" in target or target.startswith("mailto:"):
                continue
            resolved = (document.parent / target).resolve()
            if root.resolve() not in (resolved, *resolved.parents):
                raise ValueError(f"link escapes distribution: {document} -> {target}")
            if not resolved.exists():
                raise ValueError(f"broken link: {document} -> {target}")


def validate_portable(
    root: Path, version: str, expected_mcp_url: str = EXPECTED_MCP_URL
) -> None:
    manifest = load_json(root / "plugin.json")
    mcp = load_json(root / "mcp.json")
    unknown = set(manifest) - PORTABLE_FIELDS
    if unknown:
        raise ValueError(f"unknown portable manifest fields: {sorted(unknown)}")
    if (
        manifest.get("$schema")
        != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    ):
        raise ValueError("invalid plugin schema")
    if manifest.get("name") != "coinbase" or manifest.get("version") != version:
        raise ValueError("invalid plugin identity")
    if not re.fullmatch(r"[a-z0-9]+(?:[.-][a-z0-9]+)*", manifest["name"]):
        raise ValueError("invalid plugin name")
    if set(mcp) != {"$schema", "mcpServers"}:
        raise ValueError("invalid MCP top-level fields")
    if mcp.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json":
        raise ValueError("invalid MCP schema")
    server = mcp.get("mcpServers", {}).get("coinbase", {})
    if set(server) != {"type", "url"} or set(mcp["mcpServers"]) != {"coinbase"}:
        raise ValueError("invalid MCP server fields")
    if server != {"type": "streamable-http", "url": expected_mcp_url}:
        raise ValueError("invalid portable MCP server")
    for namespace, value in manifest.get("extensions", {}).items():
        if not re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z0-9-]+", namespace):
            raise ValueError(f"invalid extension namespace: {namespace}")
        if not isinstance(value, dict):
            raise ValueError(f"invalid extension value: {namespace}")
    interface = manifest["extensions"]["com.openai"]["interface"]
    for field in ("logo", "composerIcon"):
        asset = interface[field]
        asset_path = root / asset[2:] if isinstance(asset, str) else root
        resolved = asset_path.resolve()
        if (
            not isinstance(asset, str)
            or not asset.startswith("./")
            or root.resolve() not in (resolved, *resolved.parents)
            or not asset_path.is_file()
        ):
            raise ValueError(f"invalid OpenAI {field} path")
    validate_skills(root)
    validate_links(root)


def validate_chatgpt(root: Path, version: str) -> None:
    validate_portable(root, version, expected_mcp_url=EXPECTED_CHATGPT_MCP_URL)
    openai = load_json(root / "plugin.json")["extensions"]["com.openai"]
    interface = openai["interface"]
    if "publication" in interface:
        raise ValueError(
            "ChatGPT publication must sit under extensions.com.openai, not interface"
        )
    publication = openai.get("publication")
    countries = publication.get("countries") if isinstance(publication, dict) else None
    if "publication" in openai and (
        not isinstance(countries, list)
        or not countries
        or any(
            not isinstance(code, str) or not re.fullmatch(r"[A-Z]{2}", code)
            for code in countries
        )
    ):
        raise ValueError(
            "ChatGPT publication.countries must be a non-empty list of "
            "ISO-3166-1 alpha-2 country codes"
        )
    if not 1 <= len(interface.get("shortDescription", "")) <= 30:
        raise ValueError("ChatGPT shortDescription must be 1–30 characters")
    for field in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        value = interface.get(field, "")
        url = urllib.parse.urlsplit(value)
        if (
            not 1 <= len(value) <= 1024
            or url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or url.password is not None
        ):
            raise ValueError(f"invalid ChatGPT {field}")
    for field in ("logo", "composerIcon"):
        icon = ET.parse(root / interface[field]).getroot()
        if icon.get("width") != "64" or icon.get("height") != "64":
            raise ValueError(f"ChatGPT {field} must declare 64×64 dimensions")


def validate_claude(root: Path, version: str) -> None:
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"Claude plugin directory must be a regular directory: {root}")
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"symlink is not allowed in a distribution: {path}")
    for required in ("LICENSE", "README.md"):
        path = root / required
        if not path.is_file():
            raise ValueError(f"missing Claude plugin {required}: {path}")
    manifest = load_json(root / ".claude-plugin/plugin.json")
    marketplace = load_json(root / ".claude-plugin/marketplace.json")
    server = manifest.get("mcpServers", {}).get("coinbase", {})
    if manifest.get("name") != "coinbase" or manifest.get("version") != version:
        raise ValueError("invalid Claude plugin identity")
    if manifest.get("skills") != "./skills/":
        raise ValueError("invalid Claude skills path")
    if server != {"type": "http", "url": EXPECTED_CLAUDE_MCP_URL}:
        raise ValueError("invalid Claude MCP server")
    if manifest.get("privacyPolicyUrl") != "https://www.coinbase.com/legal/privacy":
        raise ValueError("invalid Claude privacy policy URL")
    for field, url in (
        ("supportUrl", "https://help.coinbase.com/en"),
        (
            "documentationUrl",
            "https://docs.cdp.coinbase.com/ai-agents/coinbase-for-agents/coinbase-mcp",
        ),
        (
            "termsOfServiceUrl",
            "https://www.coinbase.com/legal/user_agreement/united_states",
        ),
    ):
        if manifest.get(field) != url:
            raise ValueError(f"invalid Claude {field}")
    if manifest.get("icon") != "./.claude-plugin/icon.png":
        raise ValueError("invalid Claude listing icon path")
    icon = root / manifest["icon"]
    if not icon.is_file() or icon.stat().st_size >= 2_000_000:
        raise ValueError("Claude listing icon must be a PNG under 2 MB")
    with icon.open("rb") as image:
        header = image.read(24)
        if len(header) != 24:
            raise ValueError("invalid Claude listing PNG header")
        image.seek(-12, 2)
        if image.read(12) != b"\x00\x00\x00\x00IEND\xaeB`\x82":
            raise ValueError("Claude listing icon is missing its PNG end chunk")
    if not header.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"):
        raise ValueError("invalid Claude listing PNG header")
    width = int.from_bytes(header[16:20], "big")
    height = int.from_bytes(header[20:24], "big")
    if width != height or not 512 <= width <= 2048:
        raise ValueError("Claude listing icon must be square and 512–2048 pixels")
    plugin = get_single_plugin(marketplace, "Claude")
    if (
        marketplace.get("name") != "coinbase-agents"
        or plugin.get("name") != "coinbase"
        or plugin.get("source") != "./"
        or plugin.get("version") != version
    ):
        raise ValueError("invalid Claude marketplace entry")
    validate_skills(root)
    validate_links(root)


def validate_codex(root: Path, version: str) -> None:
    marketplace = load_json(root / ".agents/plugins/marketplace.json")
    plugin = get_single_plugin(marketplace, "Codex")
    expected = {"source": "local", "path": "./plugins/coinbase"}
    if plugin.get("name") != "coinbase" or plugin.get("source") != expected:
        raise ValueError("invalid Codex marketplace entry")
    validate_portable(root / "plugins/coinbase", version)


def archive(package_dir: Path, downloads: Path) -> list[Path]:
    base = downloads / package_dir.name
    paths = [package_dir, *sorted(package_dir.rglob("*"))]
    zip_path = Path(f"{base}.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive_file:
        for path in paths:
            name = path.relative_to(package_dir.parent).as_posix()
            info = zipfile.ZipInfo(
                f"{name}/" if path.is_dir() else name,
                date_time=(1980, 1, 1, 0, 0, 0),
            )
            info.create_system = 3
            info.external_attr = (
                (stat.S_IFDIR | 0o755) if path.is_dir() else (stat.S_IFREG | 0o644)
            ) << 16
            archive_file.writestr(
                info,
                b"" if path.is_dir() else path.read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
            )

    tar_path = Path(f"{base}.tar.gz")
    with tar_path.open("wb") as raw_file:
        with gzip.GzipFile(
            filename="", mode="wb", fileobj=raw_file, mtime=0
        ) as gzip_file:
            with tarfile.open(fileobj=gzip_file, mode="w") as archive_file:
                for path in paths:
                    info = tarfile.TarInfo(
                        path.relative_to(package_dir.parent).as_posix()
                    )
                    info.mtime = 0
                    info.uid = info.gid = 0
                    info.uname = info.gname = ""
                    if path.is_dir():
                        info.type = tarfile.DIRTYPE
                        info.mode = 0o755
                        archive_file.addfile(info)
                    else:
                        info.mode = 0o644
                        info.size = path.stat().st_size
                        with path.open("rb") as source:
                            archive_file.addfile(info, source)
    return [zip_path, tar_path]


def write_index(site: Path, version: str, archives: list[Path]) -> None:
    links = "\n".join(
        f'<li><a href="downloads/{html.escape(path.name)}">{html.escape(path.name)}</a></li>'
        for path in archives
    )
    (site / "index.html").write_text(
        '<!doctype html><meta charset="utf-8">'
        "<title>Coinbase agent plugins</title>"
        "<main><h1>Coinbase agent plugins</h1>"
        f"<p>Version {html.escape(version)}</p><ul>{links}"
        '<li><a href="downloads/SHA256SUMS">SHA256SUMS</a></li></ul></main>\n'
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    build_parser = subparsers.add_parser("build", help="build all plugin distributions")
    build_parser.add_argument("output", type=Path)
    subparsers.add_parser(
        "sync-claude-plugin", help="sync generated copies into src/plugins/claude"
    )
    argv = sys.argv[1:]
    if argv and argv[0] not in {"build", "sync-claude-plugin", "-h", "--help"}:
        argv = ["build", *argv]
    args = parser.parse_args(argv)

    manifest = load_json(ROOT / "src/plugins/portable/plugin.json")
    version = manifest.get("version", "")
    if not SEMVER.fullmatch(version):
        raise ValueError(f"invalid semantic version: {version}")

    claude = load_json(ROOT / "src/plugins/claude/.claude-plugin/plugin.json")
    marketplace = load_json(ROOT / "src/plugins/claude/.claude-plugin/marketplace.json")
    marketplace_plugin = get_single_plugin(marketplace, "Claude")
    if claude.get("version") != version or marketplace_plugin.get("version") != version:
        raise ValueError("distribution versions do not match")

    if args.command == "sync-claude-plugin":
        sync_claude_plugin()
        return

    if args.output.is_symlink():
        raise ValueError("output cannot be a symlink")
    output = args.output.resolve()
    if output == ROOT or output in ROOT.parents:
        raise ValueError("output cannot contain the repository")
    for source in (ROOT / "assets", ROOT / "skills", ROOT / "src"):
        if output == source or source in output.parents:
            raise ValueError("output cannot be inside a distribution source directory")
    if output.exists():
        marker = output / OUTPUT_MARKER
        if not output.is_dir() or (any(output.iterdir()) and not marker.is_file()):
            raise ValueError("refusing to replace an unrecognized output directory")
        shutil.rmtree(output)
    output.mkdir(parents=True)
    (output / OUTPUT_MARKER).touch()
    packages = output / "site/packages"
    downloads = output / "site/downloads"
    packages.mkdir(parents=True)
    downloads.mkdir(parents=True)

    portable = packages / f"coinbase-agent-plugin-v{version}"
    claude_target = packages / f"coinbase-claude-v{version}"
    codex_target = packages / f"coinbase-codex-v{version}"
    chatgpt_target = packages / f"coinbase-chatgpt-v{version}"
    build_portable(portable)
    build_claude(claude_target)
    build_codex(codex_target, portable)
    build_chatgpt(chatgpt_target)
    validate_portable(portable, version)
    validate_claude(claude_target, version)
    validate_codex(codex_target, version)
    validate_chatgpt(chatgpt_target, version)

    archives = []
    for package in (portable, claude_target, codex_target, chatgpt_target):
        archives.extend(archive(package, downloads))
    checksums = [
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}"
        for path in archives
    ]
    (downloads / "SHA256SUMS").write_text("\n".join(checksums) + "\n")
    (output / "site/latest.json").write_text(
        json.dumps(
            {
                "version": version,
                "downloads": [f"downloads/{path.name}" for path in archives],
            },
            indent=2,
        )
        + "\n"
    )
    write_index(output / "site", version, archives)


if __name__ == "__main__":
    main()
