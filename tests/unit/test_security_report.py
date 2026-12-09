"""Tests for security report rendering."""

import json

from ghbot.modes.security import SecurityCollectionReport
from ghbot.processor import RepoResult, record_unavailable
from ghbot.report_style import write_report


def render_security_report(results, *, format="plain"):
    return SecurityCollectionReport(results=list(results)).render(format)


def print_security_report(results, *, format="plain", output=None):
    write_report(render_security_report(results, format=format), output)


def _result(
    owner,
    repo,
    dependabot=None,
    code_scanning=None,
    secret_scanning=None,
    dependabot_prs=None,
    dependabot_ready_prs=None,
    dependabot_severity=None,
    code_scanning_security_severity=None,
    code_scanning_rule_severity=None,
    status="success",
):
    r = RepoResult(owner=owner, repo=repo, status=status)
    r.results["dependabot_alerts"] = dependabot
    r.results["code_scanning_alerts"] = code_scanning
    r.results["secret_scanning_alerts"] = secret_scanning
    r.results["dependabot_open_pull_requests"] = dependabot_prs
    r.results["dependabot_ready_pull_requests"] = dependabot_ready_prs
    r.results["dependabot_alerts_by_severity"] = dependabot_severity
    r.results["code_scanning_alerts_by_security_severity"] = (
        code_scanning_security_severity
    )
    r.results["code_scanning_alerts_by_rule_severity"] = code_scanning_rule_severity
    return r


class TestPrintSecurityReportSummary:
    def test_severity_breakdowns_aggregate_and_render(self, capsys):
        first = _result(
            "o",
            "a",
            dependabot=2,
            code_scanning=2,
            secret_scanning=0,
            dependabot_severity={
                "critical": 1,
                "high": 1,
                "medium": 0,
                "low": 0,
                "other": 0,
            },
            code_scanning_security_severity={
                "critical": 0,
                "high": 0,
                "medium": 1,
                "low": 0,
                "other": 0,
            },
            code_scanning_rule_severity={
                "error": 0,
                "warning": 1,
                "note": 0,
                "other": 0,
            },
        )
        second = _result(
            "o",
            "b",
            dependabot=1,
            code_scanning=None,
            secret_scanning=0,
            dependabot_severity={
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
                "other": 1,
            },
            code_scanning_security_severity=None,
        )
        first.results["oldest_dependabot_alert_created_at_by_severity"] = {
            "critical": "2026-10-01T00:00:00Z",
            "high": "2026-09-01T00:00:00+10:00",
            "medium": None,
            "low": None,
            "other": None,
        }
        second.results["oldest_dependabot_alert_created_at_by_severity"] = {
            "critical": None,
            "high": "2026-08-31T15:00:00Z",
            "medium": None,
            "low": None,
            "other": "2026-08-01T00:00:00Z",
        }

        report = SecurityCollectionReport([first, second])
        document = report.document()

        assert document["summary"]["dependabot_alerts_by_severity"] == {
            "critical": 1,
            "high": 1,
            "medium": 0,
            "low": 0,
            "other": 1,
        }
        assert document["summary"][
            "oldest_dependabot_alert_created_at_by_severity"
        ] == {
            "critical": "2026-10-01T00:00:00Z",
            "high": "2026-08-31T14:00:00Z",
            "medium": None,
            "low": None,
            "other": "2026-08-01T00:00:00Z",
        }
        assert document["summary"]["code_scanning_alerts_by_security_severity"] == {
            "critical": 0,
            "high": 0,
            "medium": 1,
            "low": 0,
            "other": 0,
        }
        assert document["summary"]["code_scanning_alerts_by_rule_severity"] == {
            "error": 0,
            "warning": 1,
            "note": 0,
            "other": 0,
        }
        assert (
            sum(
                document["summary"][
                    "code_scanning_alerts_by_security_severity"
                ].values()
            )
            + sum(document["summary"]["code_scanning_alerts_by_rule_severity"].values())
            == document["summary"]["code_scanning_alerts"]
        )

        print_security_report([first, second])
        output = capsys.readouterr().out
        lines = output.splitlines()
        assert "C1 H1 M0 L0 O1" in next(
            line for line in lines if "Dependabot severity:" in line
        )
        assert "C:2026-10-01T00:00:00Z H:2026-08-31T14:00:00Z" in next(
            line for line in lines if "Dependabot oldest alerts:" in line
        )
        assert "C0 H0 M1 L0 O0" in next(
            line for line in lines if "Code scanning severity:" in line
        )
        assert "E0 W1 N0 O0" in next(
            line for line in lines if "Code scanning rule severity:" in line
        )

    def test_all_unavailable_severity_breakdowns_remain_null(self):
        report = SecurityCollectionReport(
            [
                _result("o", "a", dependabot=None, dependabot_severity=None),
                _result("o", "b", dependabot=None, dependabot_severity=None),
            ]
        )

        assert report.document()["summary"]["dependabot_alerts_by_severity"] is None

    def test_empty_results_shows_zero_scanned(self, capsys):
        print_security_report([])
        out = capsys.readouterr().out
        assert "Repos scanned" in out
        assert "0" in out

    def test_scanned_count(self, capsys):
        results = [_result("o", "a", 1, 0, 0), _result("o", "b", 0, 0, 0)]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "2" in out

    def test_repos_with_issues_count(self, capsys):
        results = [
            _result("o", "a", dependabot=3, code_scanning=0, secret_scanning=0),
            _result("o", "b", dependabot=0, code_scanning=0, secret_scanning=0),
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "Repos with issues" in out
        # only repo a has issues
        lines = out.splitlines()
        issues_line = next(line for line in lines if "Repos with issues" in line)
        assert "1" in issues_line

    def test_dependabot_total(self, capsys):
        results = [
            _result("o", "a", dependabot=3, code_scanning=0, secret_scanning=0),
            _result("o", "b", dependabot=2, code_scanning=0, secret_scanning=0),
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        lines = out.splitlines()
        dep_line = next(
            line
            for line in lines
            if "Dependabot" in line and ":" in line and "owner" not in line.lower()
        )
        assert "5" in dep_line

    def test_all_none_for_type_shows_na(self, capsys):
        results = [
            _result("o", "a", dependabot=None, code_scanning=1, secret_scanning=0),
            _result("o", "b", dependabot=None, code_scanning=0, secret_scanning=0),
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        lines = out.splitlines()
        dep_line = next(
            line
            for line in lines
            if "Dependabot" in line and ":" in line and "owner" not in line.lower()
        )
        assert "N/A" in dep_line

    def test_mix_of_none_and_int_excludes_none_from_sum(self, capsys):
        results = [
            _result("o", "a", dependabot=None, code_scanning=3, secret_scanning=0),
            _result("o", "b", dependabot=2, code_scanning=1, secret_scanning=0),
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        lines = out.splitlines()
        dep_line = next(
            line
            for line in lines
            if "Dependabot" in line and ":" in line and "owner" not in line.lower()
        )
        # None excluded, only 2 counted
        assert "2" in dep_line
        assert "N/A" not in dep_line

    def test_dependabot_pr_totals(self, capsys):
        results = [
            _result("o", "a", 0, 0, 0, dependabot_prs=3, dependabot_ready_prs=2),
            _result("o", "b", 0, 0, 0, dependabot_prs=1, dependabot_ready_prs=0),
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        lines = out.splitlines()
        prs_line = next(line for line in lines if "Dependabot PRs:" in line)
        ready_line = next(line for line in lines if "Dependabot PRs ready:" in line)
        assert "4" in prs_line
        assert "2" in ready_line

    def test_nothing_on_stderr(self, capsys):
        print_security_report([_result("o", "a", 1, 0, 0)])
        err = capsys.readouterr().err
        assert err == ""


class TestPrintSecurityReportPerRepo:
    def test_repo_with_issues_appears_in_output(self, capsys):
        results = [
            _result("acme", "widgets", dependabot=5, code_scanning=2, secret_scanning=0)
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "acme/widgets" in out

    def test_repo_without_issues_absent_from_per_repo_section(self, capsys):
        results = [
            _result(
                "acme", "widgets", dependabot=5, code_scanning=0, secret_scanning=0
            ),
            _result("acme", "clean", dependabot=0, code_scanning=0, secret_scanning=0),
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "acme/widgets" in out
        assert "acme/clean" not in out

    def test_repo_with_all_none_absent_from_per_repo_section(self, capsys):
        results = [
            _result(
                "acme",
                "noaccess",
                dependabot=None,
                code_scanning=None,
                secret_scanning=None,
            )
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "acme/noaccess" not in out

    def test_per_repo_shows_individual_counts(self, capsys):
        results = [
            _result("acme", "widgets", dependabot=5, code_scanning=2, secret_scanning=1)
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "acme/widgets" in out
        assert "  Dependabot alerts:             5" in out
        assert "  Code scanning alerts:          2" in out
        assert "  Secret scanning alerts:        1" in out

    def test_no_issues_means_no_per_repo_section(self, capsys):
        results = [
            _result("acme", "clean", dependabot=0, code_scanning=0, secret_scanning=0)
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "acme/clean" not in out
        assert "|Repository" not in out

    def test_repos_sorted_by_owner_repo(self, capsys):
        results = [
            _result(
                "z-owner", "repo", dependabot=1, code_scanning=0, secret_scanning=0
            ),
            _result(
                "a-owner", "repo", dependabot=1, code_scanning=0, secret_scanning=0
            ),
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        a_pos = out.index("a-owner/repo")
        z_pos = out.index("z-owner/repo")
        assert a_pos < z_pos

    def test_none_values_show_na_in_plain(self, capsys):
        results = [
            _result(
                "acme",
                "mixed",
                dependabot=None,
                code_scanning=2,
                secret_scanning=0,
            )
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "  Dependabot alerts:           N/A" in out
        assert "  Code scanning alerts:          2" in out
        assert "  Secret scanning alerts:        0" in out

    def test_unavailable_metric_shows_its_reason_in_human_output(self, capsys):
        result = _result(
            "acme", "private", dependabot=None, code_scanning=0, secret_scanning=0
        )
        record_unavailable(result, "dependabot_alerts", reason="forbidden")

        print_security_report([result])

        assert "N/A (forbidden)" in capsys.readouterr().out

    def test_unavailable_code_scanning_breakdowns_show_their_reason(self, capsys):
        result = _result(
            "acme", "private", dependabot=0, code_scanning=None, secret_scanning=0
        )
        record_unavailable(result, "code_scanning_alerts", reason="forbidden")

        print_security_report([result])

        output = capsys.readouterr().out
        assert "Code scanning severity:" in output
        assert "Code scanning rule severity:" in output
        assert output.count("N/A (forbidden)") == 3

    def test_per_repo_shows_dependabot_pr_counts(self, capsys):
        results = [
            _result(
                "acme",
                "updates",
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                dependabot_prs=3,
                dependabot_ready_prs=2,
            )
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "acme/updates" in out
        assert "  Dependabot PRs:" in out
        assert "  Dependabot PRs ready:" in out

    def test_repo_with_dependabot_prs_appears_in_output(self, capsys):
        results = [
            _result(
                "acme",
                "updates",
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                dependabot_prs=1,
                dependabot_ready_prs=0,
            )
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "acme/updates" in out

    def test_repo_with_all_zero_alert_and_pr_counts_absent(self, capsys):
        results = [
            _result(
                "acme",
                "clean",
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                dependabot_prs=0,
                dependabot_ready_prs=0,
            )
        ]
        print_security_report(results)
        out = capsys.readouterr().out
        assert "acme/clean" not in out


class TestRenderSecurityReport:
    def test_table_format_uses_markdown_table(self):
        results = [
            _result("acme", "widgets", dependabot=5, code_scanning=2, secret_scanning=1)
        ]
        out = render_security_report(results, format="table")
        assert "|Repository" in out
        assert "|------------------------------------------------" in out
        assert "|acme/widgets" in out

    def test_table_format_shows_na(self):
        results = [
            _result(
                "acme",
                "mixed",
                dependabot=None,
                code_scanning=2,
                secret_scanning=0,
            )
        ]
        out = render_security_report(results, format="table")
        assert "|acme/mixed" in out
        assert "N/A" in out

    def test_table_format_shows_compact_severity_breakdowns(self):
        result = _result(
            "acme",
            "widgets",
            dependabot=2,
            code_scanning=1,
            secret_scanning=0,
            dependabot_severity={
                "critical": 1,
                "high": 1,
                "medium": 0,
                "low": 0,
                "other": 0,
            },
            code_scanning_security_severity={
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 1,
                "other": 0,
            },
            code_scanning_rule_severity={
                "error": 0,
                "warning": 1,
                "note": 0,
                "other": 0,
            },
        )

        out = render_security_report([result], format="table")

        assert "Dep Sev" in out
        assert "Scan Sec" in out
        assert "Scan Rule" in out
        row = next(
            line for line in out.splitlines() if line.startswith("|acme/widgets")
        )
        cells = [cell.strip() for cell in row.split("|")]
        assert cells[4] == "C1 H1 M0 L0 O0"
        assert cells[5] == "C0 H0 M0 L1 O0"
        assert cells[6] == "E0 W1 N0 O0"

    def test_table_shows_explicit_outcome_status_and_reason(self):
        result = _result("acme", "missing", None, None, None, status="failed")
        result.reason = "not_found"

        out = render_security_report([result], format="table")

        assert "acme/missing (failed: not_found)" in out

    def test_json_format_is_valid_json(self):
        out = render_security_report(
            [_result("acme", "widgets", 1, 2, 3)], format="json"
        )
        assert json.loads(out)

    def test_json_format_has_summary_and_repositories(self):
        out = render_security_report(
            [_result("acme", "widgets", 1, 2, 3)], format="json"
        )
        data = json.loads(out)
        assert set(data) == {"summary", "repositories"}
        assert data["summary"]["repos_scanned"] == 1
        assert data["summary"]["repos_with_issues"] == 1
        assert data["summary"]["dependabot_open_pull_requests"] is None
        assert data["summary"]["dependabot_ready_pull_requests"] is None

    def test_json_format_includes_clean_repositories(self):
        results = [
            _result("acme", "widgets", 1, 0, 0),
            _result("acme", "clean", 0, 0, 0),
        ]
        out = render_security_report(results, format="json")
        data = json.loads(out)
        assert [r["repository"] for r in data["repositories"]] == [
            "acme/widgets",
            "acme/clean",
        ]

    def test_json_format_preserves_none_as_null(self):
        out = render_security_report(
            [_result("acme", "widgets", None, 2, 0)], format="json"
        )
        data = json.loads(out)
        assert data["repositories"][0]["dependabot_alerts"] is None

    def test_json_format_includes_dependabot_pr_counts(self):
        out = render_security_report(
            [
                _result(
                    "acme", "widgets", 0, 0, 0, dependabot_prs=2, dependabot_ready_prs=1
                )
            ],
            format="json",
        )
        data = json.loads(out)
        assert data["summary"]["dependabot_open_pull_requests"] == 2
        assert data["summary"]["dependabot_ready_pull_requests"] == 1
        assert data["repositories"][0]["dependabot_open_pull_requests"] == 2
        assert data["repositories"][0]["dependabot_ready_pull_requests"] == 1

    def test_unknown_format_raises_value_error(self):
        try:
            render_security_report([], format="xml")
        except ValueError as e:
            assert "format" in str(e)
        else:
            raise AssertionError("expected ValueError")


class TestPrintSecurityReportOutput:
    def test_output_path_writes_report_to_file(self, tmp_path, capsys):
        output = tmp_path / "security.md"
        print_security_report([_result("acme", "widgets", 1, 0, 0)], output=output)
        captured = capsys.readouterr()
        assert captured.out == ""
        assert "acme/widgets" in output.read_text()

    def test_output_path_uses_requested_format(self, tmp_path):
        output = tmp_path / "security.json"
        print_security_report(
            [_result("acme", "widgets", 1, 0, 0)], format="json", output=output
        )
        assert json.loads(output.read_text())["summary"]["repos_scanned"] == 1
