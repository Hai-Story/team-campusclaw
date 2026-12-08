#!/usr/bin/env python3
"""Check local references and synchronized review criteria without network access."""

import argparse
import html
import os
import posixpath
import re
import sys
import unicodedata
from fnmatch import fnmatchcase
from itertools import zip_longest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REVIEW_SOURCE = "harness/rules/08-review.md"
REVIEW_COPIES = ("AGENTS.md", ".cursor/rules/campusclaw-review.mdc", "report.md")
TABLE_HEADER = "| 核查类 | 核查问题 | 检查手段与判据 |"
REVIEW_CLASSES = ("接口入口", "业务逻辑", "数据库操作", "公共函数", "错误处理", "安全与隐私", "性能")
PENDING_FIELDS = ("平台 CI 运行号", "主干保护生效证据", "真实用户反馈一", "真实用户反馈二",
                  "真实用户反馈三", "三分钟内录屏网盘链接")
HISTORICAL_REFERENCES = {
    "reports/review-01.md": {
        "../independent-retest.py": ("#独立复测手段对象判据结果",),
        "frontend/README.md": ("../README.md#检查",),
        "apitest/README.md": ("../README.md#检查",),
        "backend/internal/grading/prompts/verdict-v2.txt": ("../backend/internal/grading/prompts/verdict-v3.txt",),
        "review_http.go/review_store.go": ("../backend/internal/grading/review_http.go",
                                          "../backend/internal/grading/review_store.go"),
    },
    "reports/review-02.md": {"models.go": ("../backend/internal/grading/models.go",)},
    "reports/review-03.md": {"apitest/security_experiments.py": ("sec08-experiment.md#复放",)},
    "reports/handoff-zhang-steps20-21-local.md": {"apitest/security_experiments.py": ("sec08-experiment.md#复放",)},
    "reports/sec08-experiment.md": {"apitest/security_experiments.py": ("#工具执行层判据",)},
    "reports/gate-red-green.md": {"backend/mcp-server": ("../backend/", "../mcp-server/")},
}
GENERATED_DIRS = {"output", "coverage", "dist", "build", "node_modules", "uploads", "data", "tmp"}
PRIVATE_DIRS = {".git", ".secrets", "__pycache__", ".codex-log"}
TEXT_SUFFIXES = {
    ".css", ".go", ".html", ".js", ".json", ".md", ".mdc", ".mjs", ".py",
    ".sh", ".sql", ".ts", ".tsx", ".conf", ".mod", ".sum", ".txt", ".yaml", ".yml",
}
OUTPUT_SUFFIXES = {".log", ".json", ".sha256", ".gz"}
DESTINATION = r"(?P<dest><[^>]*>|(?:\\.|[^\s()\\]|\([^()\s]*\))*)"
LABEL = r"\[(?:[^\[\]\\]|\\.|\[[^\[\]]*\])*\]"
TITLE = r"""(?:[ \t]+(?:"[^"]*"|'[^']*'|\([^()]*\)))?"""
INLINE_LINK = re.compile(r"(?<!\\)!?" + LABEL + r"\([ \t]*" + DESTINATION + TITLE + r"[ \t]*\)")
LINK_DEF = re.compile(r"^[ \t]{0,3}\[(?!\^)(?P<label>[^\]]+)\]:[ \t]*" + DESTINATION + TITLE + r"[ \t]*$")
REFERENCE_LINK = re.compile(r"(?<!\\)!?\[([^\[\]]+)\]\[([^\[\]]*)\]")
URL = re.compile(r"""(?:https?://|mailto:)[^\s<>()\x60"'|，。；、]+""")
TOKEN = re.compile(r"(?:[A-Za-z0-9_.@*+/-]|\{[A-Za-z0-9_./*-]+(?:,[A-Za-z0-9_./*-]+)+\})+")
BRACE_GROUP = re.compile(r"\{([^{}]+,[^{}]+)\}")
CHANGE = re.compile(r"(?<![A-Za-z0-9])\d{4}-\d{2}-\d{2}-[a-z][a-z0-9-]*")
SCENARIO = re.compile(r"(?<![A-Za-z0-9-])((?:[A-Z]+\d+-)?S\d+)((?:[/–-]S\d+)*)(?![A-Za-z0-9])")
NUMBERED_HEADING = re.compile(r"^#{3,4} (?:Scenario|Requirement): ((?:[A-Z]+\d+-)?S\d+)\b")
CASE = re.compile(r"""--case(?:=|[ \t]+)(?:"([^"]+)"|'([^']+)'|([A-Za-z0-9_.*/-]+))""")
SUITE = re.compile(r"""--suite(?:=|[ \t]+)["']?(api|security|all)\b""")
VALIDATE = re.compile(r"\bopenspec[ \t]+validate[ \t]+([a-z0-9][a-z0-9-]*)")
MAKE = re.compile(r"(?<![A-Za-z0-9_/-])make[ \t]+((?:[A-Za-z0-9_./=-]+[ \t]*)+)")
MAKE_RULE = re.compile(r"^([A-Za-z0-9_.-]+(?:[ \t]+[A-Za-z0-9_.-]+)*):(?!=)")
FENCE = re.compile(r"^[ ]{0,3}(\x60{3,}|~{3,})")
ATX_HEADING = re.compile(r"^[ ]{0,3}#{1,6}[ \t]+(.+?)\s*#*\s*$")
EXPLICIT_ANCHOR = re.compile(r"""<[a-zA-Z][^>]*\s(?:id|name)=["']([^"']+)["'][^>]*>""")
PLACEHOLDER = re.compile(r"(?i)^(?:待填|待补|待确认|TODO|TBD|placeholder|<待填>|#)$")


def markdown_lines(text):
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        marker = FENCE.match(line)
        if marker and (fence is None or marker[1].startswith(fence)):
            fence = marker[1] if fence is None else None
            continue
        yield number, line, fence is not None


def markdown_anchors(text):
    seen, anchors = set(), set()
    previous = ""
    for _, line, fenced in markdown_lines(text):
        if fenced:
            previous = ""
            continue
        anchors.update(EXPLICIT_ANCHOR.findall(line))
        match = ATX_HEADING.match(line)
        heading = match[1] if match else ""
        if previous and re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*", line):
            heading = previous
        if heading:
            heading = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", heading)
            heading = html.unescape(re.sub(r"<[^>]*>", "", heading)).strip().lower()
            slug = "".join("-" if char.isspace() else char for char in heading
                           if char in "-_" or char.isspace() or unicodedata.category(char)[0] in "LMN")
            anchor, suffix = slug, 1
            while anchor in seen:
                anchor = f"{slug}-{suffix}"
                suffix += 1
            seen.add(anchor)
        previous = "" if match or not line.strip() else line.strip()
    return seen | anchors


def expand_group(value):
    match = BRACE_GROUP.search(value)
    if match is None:
        yield value
        return
    for part in match[1].split(","):
        yield from expand_group(value[:match.start()] + part + value[match.end():])


def reference_label(value):
    return " ".join(value.casefold().split())


def generated(value):
    parts = value.removeprefix("./").split("/")
    return (parts[0] in GENERATED_DIRS or parts[0].startswith(".env") and parts[0] != ".env.example"
            or parts[0] == ".secrets" or value.startswith(("frontend/dist/", "frontend/node_modules/")))


def external_path(value):
    return value.startswith(("/api/", "/internal/", "/app/", "/swagger/", "/usr/", "/tmp/",
                             "/proc/", "/var/", "refs/heads/", "refs/tags/", "codex/")) or value in ("/api", "/health", "/live")


class Evidence:
    def __init__(self, root):
        self.root = root
        self.files, self.dirs = set(), set()
        for directory, names, files in os.walk(root):
            folder = Path(directory)
            rel = folder.relative_to(root)
            names[:] = [name for name in names if name not in PRIVATE_DIRS
                        and not generated((rel / name).as_posix() + "/") and not (folder / name).is_symlink()]
            self.dirs.update((rel / name).as_posix() for name in names)
            self.files.update((rel / name).as_posix() for name in files
                              if not generated((rel / name).as_posix()) and not (folder / name).is_symlink())
        self.paths = self.files | self.dirs
        self.root_names = {path.partition("/")[0] for path in self.paths}
        self.cases = sorted(path.removeprefix("apitest/") for path in self.files
                            if path.startswith("apitest/cases/") and path.endswith(".py"))
        self.changes = {path.split("/")[-1] for path in self.dirs
                        if path.startswith("openspec/changes/") and CHANGE.fullmatch(path.split("/")[-1])
                        and path + "/proposal.md" in self.files}
        self.numbered = set()
        for path in sorted(self.files):
            if path.startswith("openspec/") and path.endswith("/spec.md"):
                for line in self.read(path).splitlines():
                    label = NUMBERED_HEADING.match(line)
                    if label:
                        self.numbered.add(label[1])
        self.make_targets = self.targets()
        self.errors = []
        self.pending = []

    def read(self, path):
        return (self.root / path).read_text(encoding="utf-8")

    def targets(self):
        result = set()
        if "Makefile" in self.files:
            for line in self.read("Makefile").splitlines():
                match = MAKE_RULE.match(line)
                if match:
                    result.update(target for target in match[1].split() if not target.startswith("."))
        return result

    def error(self, source, number, explanation):
        self.errors.append(f"{source}:{number}: {explanation}")

    def link(self, source, number, raw, mapped=False):
        raw = html.unescape(re.sub(r"\\([()# ])", r"\1", raw.removeprefix("<").removesuffix(">")))
        if not raw or PLACEHOLDER.fullmatch(raw):
            self.error(source, number, f"invalid link placeholder {raw!r}; use plain 待填 for pending evidence")
            return
        try:
            parsed = urlsplit(raw)
        except ValueError:
            self.error(source, number, f"malformed link {raw!r}")
            return
        if parsed.scheme or parsed.netloc:
            if not (parsed.scheme in ("http", "https", "") and parsed.netloc or parsed.scheme == "mailto" and parsed.path):
                self.error(source, number, f"invalid public link {raw!r}")
            return
        path = unquote(parsed.path)
        if path.startswith("/"):
            self.error(source, number, f"link must be repository-relative: {raw!r}")
            return
        target = posixpath.normpath(posixpath.join(posixpath.dirname(source), path)) if path else source
        if target != "." and target not in self.paths:
            aliases = HISTORICAL_REFERENCES.get(source, {})
            if not mapped and raw in aliases:
                for reference in aliases[raw]:
                    self.link(source, number, reference, mapped=True)
                return
            self.error(source, number, f"missing link target {raw!r} (resolved {target!r})")
            return
        if parsed.fragment:
            fragment = unquote(parsed.fragment)
            if target in self.files:
                if target.endswith(".md") and fragment in markdown_anchors(self.read(target)):
                    return
                if target.endswith(".html") and fragment in EXPLICIT_ANCHOR.findall(self.read(target)):
                    return
                if not target.endswith(".md"):
                    lines = re.fullmatch(r"L([1-9]\d*)(?:-L([1-9]\d*))?", fragment)
                    if lines and int(lines[1]) <= int(lines[2] or lines[1]) <= len(self.read(target).splitlines()):
                        return
            self.error(source, number, f"missing anchor #{fragment} in {target} (link {raw!r})")

    def path_matches(self, value, source, go_package):
        base = posixpath.dirname(source)
        if value.startswith("../"):
            expected = posixpath.normpath(posixpath.join(base, value))
            return [expected] if expected == "." or expected in self.paths else []
        candidate = value.removeprefix("./").rstrip("/")
        root_name = candidate.partition("/")[0]
        if "*" not in candidate:
            for exact in (candidate, posixpath.join(base, candidate)):
                if exact in self.paths:
                    return [exact]
        if root_name in self.root_names:
            return sorted(path for path in self.paths if "*" in candidate and fnmatchcase(path, candidate))
        if value.startswith("./") and not go_package:
            return []
        return sorted(path for path in self.paths
                      if fnmatchcase(path, "*/" + candidate) or fnmatchcase(path, candidate))

    def file_ref(self, source, number, value, go_package):
        aliases = HISTORICAL_REFERENCES.get(source, {})
        literal = value.removeprefix("./").rstrip("/")
        relative = posixpath.normpath(posixpath.join(posixpath.dirname(source), value))
        if value in aliases and literal not in self.paths and relative not in self.paths:
            for reference in aliases[value]:
                self.link(source, number, reference, mapped=True)
            return []
        resolved = []
        for expanded in expand_group(value):
            matches = self.path_matches(expanded, source, go_package)
            if not matches:
                self.error(source, number, f"missing repository path {expanded!r} (reference {value!r})")
            elif len(matches) > 1 and "*" not in expanded:
                self.error(source, number, f"ambiguous repository path {expanded!r}: {', '.join(matches)}")
            else:
                resolved.extend(matches)
        return resolved

    def scan_text(self, source, number, text):
        text = URL.sub(" ", text)
        for command in re.split(r"[\x60;|&，；]", text):
            suite_flag = SUITE.search(command)
            suite = suite_flag[1] if suite_flag else "all"
            for match in CASE.finditer(command):
                value = next(group for group in match.groups() if group is not None)
                if not any(value in case and (suite == "all" or case.startswith(f"cases/{suite}/"))
                           for case in self.cases):
                    self.error(source, number, f"no API test matches --case {value!r} in suite {suite!r}")
        text = CASE.sub(" ", text)
        for match in MAKE.finditer(text):
            for target in match[1].rstrip(".").split():
                if not target.startswith("-") and "=" not in target and target not in self.make_targets:
                    self.error(source, number, f"unknown Make target {target!r}")
        for change in sorted(set(CHANGE.findall(text)) | set(VALIDATE.findall(text))):
            if change not in self.changes:
                self.error(source, number, f"unknown OpenSpec change {change!r}")
        for scenario, suffix in SCENARIO.findall(text):
            prefix = scenario.partition("-")[0] + "-" if "-" in scenario else ""
            for label in [scenario, *(prefix + part for part in re.findall(r"S\d+", suffix))]:
                if label not in self.numbered:
                    self.error(source, number, f"unknown OpenSpec Scenario {label!r}")

        go_package = bool(re.search(r"\bgo (?:test|build|vet)\b|\bgovulncheck\b", text))
        output_context = False
        resolved_names = set()
        for match in TOKEN.finditer(text):
            value = match[0].rstrip(".")
            if not value or match[0] == "./..." or value == "Node.js" or external_path(value):
                continue
            if generated(value):
                output_context |= value.removeprefix("./").startswith("output/")
                continue
            suffix = Path(value).suffix
            if "/" not in value and (value in resolved_names or suffix in OUTPUT_SUFFIXES and output_context):
                continue  # File names abbreviated after a path on the same line.
            start = value.split("/", 1)[0]
            before = text[:match.start()].rstrip()
            named_directory = (value.endswith("/") and re.match(r"^[a-z.]", value)
                               and before.endswith(("目录", "路径", "\x60", '"', "'")))
            if (value in self.paths or start in self.root_names and "/" in value
                    or value.startswith(("./", "../")) or suffix in TEXT_SUFFIXES
                    or start.endswith(tuple(TEXT_SUFFIXES)) or named_directory):
                resolved_names.update(Path(path).name for path in self.file_ref(source, number, value, go_package))

    def report(self, path):
        content = self.read(path)
        lines = list(markdown_lines(content))
        definitions = {reference_label(match["label"]) for _, line, fenced in lines if not fenced
                       if (match := LINK_DEF.match(line))}
        for number, line, fenced in lines:
            if not fenced:
                definition = LINK_DEF.match(line)
                if definition:
                    self.link(path, number, definition["dest"])
                    continue
                for match in INLINE_LINK.finditer(line):
                    if line[:match.start()].count("\x60") % 2 == 0:
                        self.link(path, number, match["dest"])
                line = INLINE_LINK.sub(" ", line)
                for match in REFERENCE_LINK.finditer(line):
                    label = match[2] or match[1]
                    if reference_label(label) not in definitions and line[:match.start()].count("\x60") % 2 == 0:
                        self.error(path, number, f"undefined Markdown link reference {label!r}")
            self.scan_text(path, number, line)
        if path != "report.md":
            return
        for field in PENDING_FIELDS:
            marker = f"**{field}**"
            occurrences = [(number, line.partition(marker)[2].lstrip(" \t：:").rstrip())
                           for number, line, fenced in lines if not fenced and marker in line]
            if len(occurrences) != 1:
                number = occurrences[-1][0] if occurrences else 1
                self.error(path, number, f"expected one evidence field {field!r}, found {len(occurrences)}")
                continue
            number, value = occurrences[0]
            value = value.removesuffix("\\").rstrip()
            if re.match(r"待填(?=$|[\s，。；、,.;])", value):
                self.pending.append(field)
            elif not INLINE_LINK.match(value):
                self.error(path, number, f"{field} must be marked 待填 or link to evidence")

    def review_table(self, path):
        if path not in self.files:
            self.error(path, 1, "missing review rule")
            return 1, []
        lines = self.read(path).splitlines()
        starts = [i for i, line in enumerate(lines) if line == TABLE_HEADER]
        if len(starts) != 1:
            self.error(path, starts[0] + 1 if starts else 1, "expected exactly one seven-class review table")
            return 1, []
        start = starts[0]
        rows = [lines[start]]
        for line in lines[start + 1:]:
            if not line.startswith("|"):
                break
            rows.append(line)
        return start + 1, rows

    def check_review_tables(self):
        start, source_rows = self.review_table(REVIEW_SOURCE)
        if source_rows:
            body = [line.split("|")[1:-1] for line in source_rows[2:]]
            if (source_rows[1:2] != ["| --- | --- | --- |"] or len(body) != 7
                    or any(len(row) != 3 or not all(cell.strip() for cell in row) for row in body)
                    or tuple(row[0].strip() for row in body) != REVIEW_CLASSES):
                self.error(REVIEW_SOURCE, start, "expected seven review classes with three nonempty columns")
        for path in REVIEW_COPIES:
            start, rows = self.review_table(path)
            for offset, (expected, actual) in enumerate(zip_longest(source_rows, rows)):
                if expected != actual:
                    self.error(path, start + offset, f"review table differs from {REVIEW_SOURCE}")
                    break

    def verify(self):
        roots = {"report.md", "README.md"}
        for missing in sorted(roots - self.files):
            self.error(missing, 1, "missing root document")
        paths = sorted(path for path in self.files if path in roots or re.fullmatch(r"reports/[^/]+\.md", path))
        for path in paths:
            self.report(path)
        self.check_review_tables()
        return self.errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root for offline verification")
    args = parser.parse_args()
    try:
        evidence = Evidence(args.root.resolve())
        errors = evidence.verify()
    except (OSError, ValueError) as error:
        print(f"FAIL report evidence: {error}", file=sys.stderr)
        return 1
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("PASS report evidence and review tables")
    if evidence.pending:
        print(f"待填 {len(evidence.pending)} 项 · " + "、".join(evidence.pending))
    return 0


if __name__ == "__main__":
    sys.exit(main())
