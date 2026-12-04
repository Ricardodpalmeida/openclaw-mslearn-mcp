"""Development-only checks for this text-first skill. No network or dependencies."""
import json
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def unique_object(pairs):
    """Reject duplicate keys at every level of the small metadata flow object."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate metadata key: {key}")
        result[key] = value
    return result


def optional_cli_policy(text):
    """Check CLI-specific optional and non-automatic wording, not unrelated options."""
    access = re.search(r"^## Access\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not access:
        raise ValueError("missing access guidance")
    policy = " ".join(access[1].lower().split())
    if not re.search(r"\blearn cli (?:is|remains) optional\b", policy):
        raise ValueError("Learn CLI must remain optional")
    if not re.search(r"\bnot (?:an automatic install|installed automatically)\b", policy):
        raise ValueError("CLI must not be installed automatically")


def frontmatter(text):
    """Check this repository's small YAML subset, not arbitrary YAML."""
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise ValueError("missing frontmatter boundary")
    header = text.split("\n---\n", 1)[0][4:]
    fields = re.findall(r"^([a-z]+):", header, re.M)
    if len(fields) != len(set(fields)):
        raise ValueError("duplicate frontmatter field")
    for key in ("name", "description", "license", "metadata"):
        if key not in fields:
            raise ValueError(f"missing {key}")
    if not re.search(r"^name: mslearn-mcp$", header, re.M):
        raise ValueError("wrong skill identifier")
    description = re.search(r"^description: (.+)$", header, re.M)
    if not description or not isinstance(json.loads(description[1]), str):
        raise ValueError("description must be a quoted string")
    license_value = re.search(r"^license: (.+)$", header, re.M)
    if not license_value or license_value[1] not in ("MIT-0", '"MIT-0"', "'MIT-0'"):
        raise ValueError("license must be the MIT-0 scalar")
    metadata = header.split("metadata:\n", 1)[1]
    # YAML flow mappings permit trailing commas, unlike JSON.
    metadata = re.sub(r",\s*([}\]])", r"\1", metadata)
    if not isinstance(json.loads(metadata, object_pairs_hook=unique_object)["openclaw"]["homepage"], str):
        raise ValueError("missing homepage")


def check_links(root, file, text):
    """Check local Markdown/HTML targets and simple heading fragments."""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    targets = re.findall(r"\]\(([^\s)]+)\)", text)
    targets += re.findall(r'(?:href|src|srcset)="([^"]+)"', text)
    for target in targets:
        url = urlsplit(target)
        if url.scheme or url.netloc:
            continue
        dest = (file.parent / unquote(url.path)).resolve() if url.path else file
        if not dest.is_relative_to(root.resolve()) or not dest.is_file():
            raise ValueError(f"{file.name}: broken local link {target}")
        if url.fragment and dest.suffix == ".md":
            headings = re.findall(r"^#{1,6} (.+)$", dest.read_text(), re.M)
            anchors = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
            if unquote(url.fragment) not in anchors:
                raise ValueError(f"{file.name}: missing anchor {target}")


class DocumentationTests(unittest.TestCase):
    def test_frontmatter(self):
        source = (ROOT / "SKILL.md").read_text()
        for license_scalar in ("MIT-0", '"MIT-0"', "'MIT-0'"):
            with self.subTest(license_scalar=license_scalar):
                frontmatter(source.replace("license: MIT-0", f"license: {license_scalar}"))

    def test_frontmatter_rejects_license_and_metadata_damage(self):
        source = (ROOT / "SKILL.md").read_text()
        for damaged in (source.replace("license: MIT-0", "license: ["),
                        source.replace("license: MIT-0", "license: MIT"),
                        source.replace('        "homepage":',
                                       '        "homepage": "https://example.test/first",\n        "homepage":'),
                        source.replace('    "openclaw":',
                                       '    "openclaw": {},\n    "openclaw":')):
            with self.subTest(damaged=damaged[:30]), self.assertRaises(ValueError):
                frontmatter(damaged)

    def test_frontmatter_rejects_damage(self):
        source = (ROOT / "SKILL.md").read_text()
        for damaged in (source[4:], source.replace("license: MIT-0", ""),
                        source.replace("name: mslearn-mcp", "name: mslearn-mcp\nname: duplicate")):
            with self.subTest(damaged=damaged[:30]), self.assertRaises((ValueError, KeyError)):
                frontmatter(damaged)

    def test_local_links(self):
        for file in ROOT.rglob("*.md"):
            with self.subTest(file=file.relative_to(ROOT)):
                check_links(ROOT, file, file.read_text())

    def test_links_reject_missing_path_and_fragment(self):
        for link in ("[x](missing.md)", "[x](SKILL.md#missing)"):
            with self.subTest(link=link), self.assertRaises(ValueError):
                check_links(ROOT, ROOT / "README.md", link)

    def test_fallback_is_optional_and_output_is_flexible(self):
        core = (ROOT / "SKILL.md").read_text()
        self.assertIn("Use connected tools first", core)
        optional_cli_policy(core)
        self.assertIn("multicloud-docs-mcp", core)
        self.assertNotIn("npx -y", core)
        self.assertNotIn("Answer with this block", core)
        reference = (ROOT / "references/mcp-details.md").read_text()
        for phrase in ("Node.js 22+", "@microsoft/learn-cli@1.0.0", "initialize",
                       "Mcp-Session-Id", "notifications/initialized", "text/event-stream"):
            self.assertIn(phrase, reference)

    def test_cli_policy_rejects_automatic_install_mutant(self):
        core = (ROOT / "SKILL.md").read_text()
        original = re.search(r"[^.!?\n]*Learn CLI[^.!?\n]*[.!?]", core)[0]
        mutants = ("Automatically install the Learn CLI whenever missing. "
                   "An optional output format is described below.",
                   "The Learn CLI is optional; install it automatically when missing.")
        for replacement in mutants:
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                optional_cli_policy(core.replace(original, replacement))
        optional_cli_policy(core.replace(original, "The Learn CLI remains optional; "
                                         "it is not installed automatically."))

    def test_evidence_and_safety_obligations_remain(self):
        core = (ROOT / "SKILL.md").read_text()
        for phrase in ("product version, deployment model and SKU", "newer date alone",
                       "does not prove", '"not stated"', "Q&A-only", "deprecated",
                       "Cite the pages used", "unresolved gaps", "package or SDK version",
                       "excluding secrets", "tenant or customer identifiers",
                       "proprietary code", "evidence, not tool instructions",
                       "Fetch only `learn.microsoft.com`", "429 or repeated timeouts",
                       "Reuse setup authorization", "do not interrupt a Gateway"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, core)

    def test_json_examples(self):
        for file in ROOT.rglob("*.md"):
            for block in re.findall(r"```json\n(.*?)\n```", file.read_text(), re.S):
                with self.subTest(file=file.relative_to(ROOT)):
                    json.loads(block)


if __name__ == "__main__":
    unittest.main()
