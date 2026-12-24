from __future__ import annotations

import pytest

from scripts.security_gate import analyze_reports, trivy_high_detail_summary


def test_audit_summary_counts_secrets_and_findings() -> None:
    summary = analyze_reports(
        [{"RuleID": "fake-token"}],
        {"results": [{"extra": {"severity": "ERROR"}}], "errors": []},
        {"results": [{"issue_severity": "HIGH"}], "errors": []},
        {
            "Results": [
                {
                    "Vulnerabilities": [{"Severity": "CRITICAL"}],
                    "Licenses": [{"Name": "Example License"}],
                }
            ]
        },
        {
            "Results": [
                {
                    "Secrets": [{"RuleID": "generic-secret"}],
                    "Misconfigurations": [{"Severity": "HIGH"}],
                }
            ]
        },
    )

    assert summary["secrets"] == 2
    assert summary["semgrep_high_critical"] == 1
    assert summary["bandit_high_critical"] == 1
    assert summary["trivy_high_critical"] == 2
    assert summary["trivy_licenses"] == 1
    assert summary["trivy_secrets"] == 1
    assert summary["trivy_misconfigurations"] == 1
    assert summary["high_critical"] == 4
    assert summary["severity_counts"] == {"critical": 1, "high": 3, "medium": 0, "low": 0}


def test_low_findings_are_not_counted_as_high_or_critical() -> None:
    summary = analyze_reports(
        [],
        {"results": [{"extra": {"severity": "WARNING"}}], "errors": []},
        {"results": [{"issue_severity": "LOW"}], "errors": []},
        {"Results": [{"Vulnerabilities": [{"Severity": "MEDIUM"}]}]},
    )

    assert summary["secrets"] == 0
    assert summary["high_critical"] == 0


def test_missing_or_error_reports_are_rejected() -> None:
    with pytest.raises(ValueError, match="scanner or rule errors"):
        analyze_reports(
            [],
            {"results": [], "errors": [{"message": "rule failure"}]},
            {"results": [], "errors": []},
            {"Results": []},
        )

    with pytest.raises(ValueError, match="results array"):
        analyze_reports([], {"errors": []}, {"results": [], "errors": []}, {"Results": []})


def test_zap_high_alerts_count_toward_the_gate() -> None:
    summary = analyze_reports(
        [],
        {"results": [], "errors": []},
        {"results": [], "errors": []},
        {"Results": []},
        {"Results": []},
        {
            "site": [
                {
                    "alerts": [
                        {"riskcode": "3", "riskdesc": "High (Medium)"},
                        {"riskcode": "2", "riskdesc": "Medium (Medium)"},
                    ]
                }
            ]
        },
    )

    assert summary["zap_alerts"] == 2
    assert summary["zap_high_critical"] == 1
    assert summary["high_critical"] == 1


def test_zap_report_without_sites_is_rejected() -> None:
    with pytest.raises(ValueError, match="site array"):
        analyze_reports([], {"results": []}, {"results": []}, {"Results": []}, zap={"site": []})


def test_trivy_detail_summary_lists_high_package_and_fix_without_secret_fields() -> None:
    summary = trivy_high_detail_summary(
        [
            {
                "Results": [
                    {
                        "Target": "requirements.txt",
                        "Vulnerabilities": [
                            {
                                "VulnerabilityID": "CVE-2026-1234",
                                "PkgName": "sample-package",
                                "InstalledVersion": "1.0",
                                "FixedVersion": "1.1",
                                "Severity": "HIGH",
                                "Secret": "must-not-be-shown",
                            }
                        ],
                    }
                ]
            }
        ]
    )

    assert "CVE-2026-1234" in summary
    assert "sample-package" in summary
    assert "1.1" in summary
    assert "must-not-be-shown" not in summary
