import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.verify_report_evidence import (
    PENDING_FIELDS,
    REVIEW_CLASSES,
    REVIEW_COPIES,
    REVIEW_SOURCE,
    TABLE_HEADER,
)

SCRIPT = Path(__file__).with_name("verify_report_evidence.py")
CHANGE = "2026-12-02-demonstration"
SUPPORT = "reports/support.md"


class VerifyReportEvidenceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="campusclaw-report-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        table = "\n".join([TABLE_HEADER, "| --- | --- | --- |",
                           *(f"| {name} | question | judgment |" for name in REVIEW_CLASSES)]) + "\n"
        for path in (REVIEW_SOURCE, *REVIEW_COPIES):
            self.write(path, table)
        self.write("Makefile", ".PHONY: check-report\ncheck-report:\n\ttrue\n")
        self.write("README.md", "# 项目\n\n## 检查\n")
        self.write("docs/Guide Intro.md", "# 手段与判据\n\n## 命令\n\n## 命令\n")
        self.write("backend/internal/grading/store.go", "package grading\n")
        self.write("backend/internal/grading/query.go", "package grading\n")
        self.write("apitest/cases/api/tasks/GET.py", "# Fixture")
        self.write(f"openspec/changes/{CHANGE}/proposal.md", "## Why\n")
        self.write(f"openspec/changes/{CHANGE}/specs/demo/spec.md", "#### Scenario: F2-S1 验证\n")
        self.write("report.md", "# 报告\n\n" + "\n".join(f"**{name}** 待填" for name in PENDING_FIELDS)
                   + "\n\n" + table)
        self.write(SUPPORT, """# 证据

[手段](../docs/Guide%20Intro.md#手段与判据) · [重复标题](<../docs/Guide Intro.md#命令-1>)
规则见 [复跑][check]，文件见 \x60grading/store.go\x60 和 \x60backend/internal/grading/{store,query}.go\x60。
[check]: ../README.md#检查
路径 \x60backend/internal/grading/\x60。
\x60\x60\x60bash
make check-report
python3 apitest/cases/api/tasks/GET.py --suite api --case api/tasks/GET.py
openspec validate 2026-12-02-demonstration --strict
\x60\x60\x60
F2-S1 结果写入 output/probe/example.json 和 trace.json。
GET /api/openapi.json，容器路径 /app/settings.json，Git \x60codex/demo\x60，比例 4/5。
""")

    def write(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def verify(self):
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root)],
                              text=True, capture_output=True, check=False)

    def assert_failure(self, result, source, value):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertRegex(result.stderr, rf"{source}:\d+:")
        self.assertIn(value, result.stderr)

    def test_current_references_and_pending_fields_pass(self):
        """F6-S1: keep the required fields scoped to the final report."""
        self.assertEqual(PENDING_FIELDS, ("平台 CI 运行号", "主干保护生效证据", "演示视频下载地址"))
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("待填 3 项 · " + "、".join(PENDING_FIELDS), result.stdout.splitlines())

    def test_each_invalid_reference_exits_nonzero(self):
        for content, diagnostic in (
            ("[坏文件](../docs/absent.md)", "missing link target '../docs/absent.md'"),
            ("[坏锚点](../README.md#未知)", "missing anchor #未知"),
            ("[坏引用]: ../README.md#未知", "missing anchor #未知"),
            ("[未定义][bad-id]", "undefined Markdown link reference 'bad-id'"),
            ("正文见 backend/internal/absent/。", "missing repository path 'backend/internal/absent/'"),
            ("\x60\x60\x60bash\npython3 grading/absent.py\n\x60\x60\x60", "missing repository path 'grading/absent.py'"),
            ("见 backend/internal/grading/{store,absent}.go。", "missing repository path 'backend/internal/grading/absent.go'"),
            ("python3 runner --suite security --case=api/tasks/GET.py", "no API test matches --case 'api/tasks/GET.py' in suite 'security'"),
            ("\x60make check-report unknown-target\x60", "unknown Make target 'unknown-target'"),
            ("openspec validate 2026-12-02-missing --strict", "unknown OpenSpec change '2026-12-02-missing'"),
            ("证据对应 F2-S1/S99", "unknown OpenSpec Scenario 'F2-S99'"),
            ("[录像](待填)", "invalid link placeholder '待填'"),
        ):
            with self.subTest(content=content):
                self.write("reports/negative.md", content)
                self.assert_failure(self.verify(), "reports/negative.md", diagnostic)

    def test_required_field_needs_pending_label_or_evidence(self):
        """F6-S2: reject missing or invalid recording evidence."""
        report = (self.root / "report.md").read_text(encoding="utf-8")
        field = "**演示视频下载地址**"
        for replacement, diagnostic in (
            ("", "expected one evidence field '演示视频下载地址', found 0"),
            (f"{field} 稍后", "演示视频下载地址 must be marked 待填"),
        ):
            with self.subTest(replacement=replacement):
                self.write("report.md", report.replace(f"{field} 待填", replacement))
                self.assert_failure(self.verify(), "report.md", diagnostic)

    def test_historical_mapping_still_checks_target(self):
        name = "reports/review-01.md"
        self.write(name, "旧说明见 \x60frontend/README.md\x60。")
        self.assertEqual(self.verify().returncode, 0)
        self.write("README.md", "# 项目\n")
        self.assert_failure(self.verify(), name, "missing anchor #检查")

    def test_readme_links_are_verified(self):
        self.write("README.md", "# 项目\n\n## 检查\n\n[复测](reports/support.md#过时标题)\n")
        self.assert_failure(self.verify(), "README.md", "missing anchor #过时标题")

    def test_current_file_takes_precedence_over_historical_mapping(self):
        name = "reports/review-01.md"
        self.write(name, "说明在 `frontend/README.md`。")
        self.write("frontend/README.md", "# 现行说明\n")
        self.write(SUPPORT, "# 证据\n")
        self.write("README.md", "# 项目\n")
        self.assertEqual(self.verify().returncode, 0)

    def test_recording_evidence_reduces_pending_count(self):
        """F6-S1: a recording link clears the last pending field."""
        report = (self.root / "report.md").read_text(encoding="utf-8")
        report = report.replace("**平台 CI 运行号** 待填",
                                "**平台 CI 运行号** [CI](https://github.com/example/demo/actions/runs/42)")
        report = report.replace("**主干保护生效证据** 待填", "**主干保护生效证据** [配置](README.md#检查)")
        self.write("report.md", report)
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("待填 1 项 · 演示视频下载地址", result.stdout.splitlines())

        self.write("report.md", report.replace(
            "**演示视频下载地址** 待填",
            "**演示视频下载地址**：[https://example.com/demo-video]"
            "(https://example.com/demo-video)（北大网盘）\\",
        ))
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("待填", result.stdout)

    def test_review_copy_drift_fails(self):
        for name in REVIEW_COPIES:
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_text()
                path.write_text(original.replace("judgment", "different", 1))
                self.assert_failure(self.verify(), name, f"review table differs from {REVIEW_SOURCE}")
                path.write_text(original)
