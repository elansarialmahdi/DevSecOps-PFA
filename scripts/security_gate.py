"""Collect scanner reports and apply the audit/block quality gate."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPORTS = Path(os.getenv("SECURITY_REPORT_DIR", ROOT / "work" / "security-reports"))


def run_scanner(name: str, command: list[str], report_path: Path) -> Any:
    """Run one scanner and fail closed if it errors or emits no valid report."""
    result = subprocess.run(command, cwd=ROOT, check=False, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{name} failed with exit code {result.returncode}")
    if not report_path.is_file():
        raise RuntimeError(f"{name} did not create its report: {report_path}")
    try:
        return json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"{name} created an unreadable report") from error


def read_report(name: str, report_path: Path) -> dict[str, Any] | list[Any]:
    if not report_path.is_file():
        raise RuntimeError(f"{name} report is missing: {report_path}")
    try:
        return json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"{name} created an unreadable report") from error


def analyze_reports(
    gitleaks: list[dict[str, Any]],
    semgrep: dict[str, Any],
    bandit: dict[str, Any],
    trivy: dict[str, Any],
    trivy_image: dict[str, Any] | None = None,
    zap: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate scanner report shapes and return counts used by the gate."""
    if not isinstance(gitleaks, list):
        raise ValueError("Gitleaks report must be a JSON array")
    if not isinstance(semgrep, dict) or not isinstance(semgrep.get("results"), list):
        raise ValueError("Semgrep report is missing its results array")
    if semgrep.get("errors"):
        raise ValueError("Semgrep reported scanner or rule errors")
    if not isinstance(bandit, dict) or not isinstance(bandit.get("results"), list):
        raise ValueError("Bandit report is missing its results array")
    if bandit.get("errors"):
        raise ValueError("Bandit reported parse or scanner errors")
    if not isinstance(trivy, dict) or not isinstance(trivy.get("Results"), list):
        raise ValueError("Trivy report is missing its Results array")
    if trivy_image is not None and (
        not isinstance(trivy_image, dict) or not isinstance(trivy_image.get("Results"), list)
    ):
        raise ValueError("Trivy image report is missing its Results array")
    zap_alerts: list[dict[str, Any]] = []
    if zap is not None:
        if not isinstance(zap, dict):
            raise ValueError("ZAP report must be a JSON object")
        sites = zap.get("site")
        if not isinstance(sites, list) or not sites:
            raise ValueError("ZAP report is missing its site array")
        for site in sites:
            if not isinstance(site, dict) or not isinstance(site.get("alerts"), list):
                raise ValueError("ZAP report has an invalid site entry")
            zap_alerts.extend(site["alerts"])

    semgrep_high = [
        finding
        for finding in semgrep["results"]
        if str(finding.get("extra", {}).get("severity", "")).upper()
        in {"ERROR", "HIGH", "CRITICAL"}
    ]
    bandit_high = [
        finding
        for finding in bandit["results"]
        if str(finding.get("issue_severity", "")).upper() in {"HIGH", "CRITICAL"}
    ]
    trivy_reports = [trivy] + ([trivy_image] if trivy_image else [])
    trivy_vulnerabilities = [
        vulnerability
        for report in trivy_reports
        for result in report["Results"]
        for vulnerability in result.get("Vulnerabilities", [])
    ]
    trivy_licenses = [
        license_finding
        for report in trivy_reports
        for result in report["Results"]
        for license_finding in result.get("Licenses", [])
    ]
    trivy_secrets = [
        finding
        for report in trivy_reports
        for result in report["Results"]
        for finding in result.get("Secrets", [])
    ]
    trivy_misconfigurations = [
        finding
        for report in trivy_reports
        for result in report["Results"]
        for finding in result.get("Misconfigurations", [])
    ]
    trivy_high = [
        vulnerability
        for vulnerability in trivy_vulnerabilities
        if str(vulnerability.get("Severity", "")).upper() in {"HIGH", "CRITICAL"}
    ]
    trivy_high.extend(
        finding
        for finding in trivy_misconfigurations
        if str(finding.get("Severity", "")).upper() in {"HIGH", "CRITICAL"}
    )
    zap_high = [
        alert
        for alert in zap_alerts
        if str(alert.get("riskcode", "")) == "3"
        or str(alert.get("riskdesc", "")).strip().upper().startswith("HIGH")
        or str(alert.get("riskdesc", "")).strip().upper().startswith("CRITICAL")
    ]

    severities = {"critical": 0, "high": 0, "medium": 0, "low": 0}

    def count_severity(value: Any, *, error_is_high: bool = False) -> None:
        severity = str(value or "").strip().upper()
        if severity == "ERROR" and error_is_high:
            severity = "HIGH"
        key = severity.lower()
        if key in severities:
            severities[key] += 1

    for finding in semgrep["results"]:
        count_severity(finding.get("extra", {}).get("severity"), error_is_high=True)
    for finding in bandit["results"]:
        count_severity(finding.get("issue_severity"))
    for report in trivy_reports:
        for result in report["Results"]:
            for key in ("Vulnerabilities", "Misconfigurations"):
                for finding in result.get(key, []):
                    count_severity(finding.get("Severity"))
    for alert in zap_alerts:
        risk = str(alert.get("riskcode", ""))
        risk_description = str(alert.get("riskdesc", "")).strip().upper()
        if risk_description.startswith("CRITICAL"):
            count_severity("CRITICAL")
        elif risk == "3" or risk_description.startswith("HIGH"):
            count_severity("HIGH")
        elif risk == "2" or risk_description.startswith("MEDIUM"):
            count_severity("MEDIUM")
        elif risk == "1" or risk_description.startswith("LOW"):
            count_severity("LOW")

    return {
        "severity_counts": severities,
        "secrets": len(gitleaks) + len(trivy_secrets),
        "semgrep": len(semgrep["results"]),
        "semgrep_high_critical": len(semgrep_high),
        "bandit": len(bandit["results"]),
        "bandit_high_critical": len(bandit_high),
        "trivy_vulnerabilities": len(trivy_vulnerabilities),
        "trivy_licenses": len(trivy_licenses),
        "trivy_secrets": len(trivy_secrets),
        "trivy_misconfigurations": len(trivy_misconfigurations),
        "trivy_high_critical": len(trivy_high),
        "zap_alerts": len(zap_alerts),
        "zap_high_critical": len(zap_high),
        "high_critical": len(semgrep_high) + len(bandit_high) + len(trivy_high) + len(zap_high),
    }


def trivy_high_detail_summary(reports: list[dict[str, Any]]) -> str:
    """Format deduplicated, non-secret Trivy High/Critical details for Actions."""
    findings: set[tuple[str, str, str, str, str, str]] = set()
    for report in reports:
        for result in report.get("Results", []):
            target = str(result.get("Target", "unknown"))
            for vulnerability in result.get("Vulnerabilities", []):
                severity = str(vulnerability.get("Severity", "")).upper()
                if severity not in {"HIGH", "CRITICAL"}:
                    continue
                row = (
                    severity,
                    str(vulnerability.get("VulnerabilityID", "unknown")),
                    str(vulnerability.get("PkgName", "unknown")),
                    str(vulnerability.get("InstalledVersion", "-")),
                    str(vulnerability.get("FixedVersion", "-")),
                    target,
                )
                findings.add(row)
            for misconfiguration in result.get("Misconfigurations", []):
                severity = str(misconfiguration.get("Severity", "")).upper()
                if severity not in {"HIGH", "CRITICAL"}:
                    continue
                row = (
                    severity,
                    str(misconfiguration.get("ID", "misconfiguration")),
                    "Configuration",
                    "-",
                    "-",
                    target,
                )
                findings.add(row)

    def cell(value: str) -> str:
        return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ")

    lines = [
        "| Severity | ID | Package | Installed | Fixed | Target |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in sorted(findings):
        lines.append("| " + " | ".join(cell(value) for value in row) + " |")
    return "\n".join(lines)


def main() -> int:
    stage = os.getenv("SECURITY_SCAN_STAGE", "gate").strip().lower()
    REPORTS.mkdir(parents=True, exist_ok=True)
    gitleaks_path = REPORTS / "gitleaks.json"
    semgrep_path = REPORTS / "semgrep.json"
    bandit_path = REPORTS / "bandit.json"
    trivy_path = REPORTS / "trivy.json"
    trivy_image_path = REPORTS / "trivy-image.json"
    try:
        if stage == "static":
            gitleaks_exe = shutil.which("gitleaks")
            semgrep_exe = shutil.which("semgrep")
            trivy_exe = shutil.which("trivy")
            for name, executable in (
                ("Gitleaks", gitleaks_exe),
                ("Semgrep", semgrep_exe),
                ("Trivy", trivy_exe),
            ):
                if not executable:
                    raise RuntimeError(f"{name} is not installed or not on PATH")

            run_scanner(
                "Gitleaks",
                [
                    gitleaks_exe,
                    "dir",
                    "--redact",
                    "--exit-code",
                    "0",
                    "--report-format",
                    "json",
                    "--report-path",
                    str(gitleaks_path),
                    str(ROOT),
                ],
                gitleaks_path,
            )
            run_scanner(
                "Semgrep",
                [
                    semgrep_exe,
                    "scan",
                    "--config",
                    "p/python",
                    "--json",
                    "--output",
                    str(semgrep_path),
                    "app",
                ],
                semgrep_path,
            )
            run_scanner(
                "Bandit",
                [
                    sys.executable,
                    "-m",
                    "bandit",
                    "-r",
                    "app",
                    "-f",
                    "json",
                    "-o",
                    str(bandit_path),
                    "--exit-zero",
                ],
                bandit_path,
            )
            run_scanner(
                "Trivy filesystem",
                [
                    trivy_exe,
                    "fs",
                    "--scanners",
                    "vuln,license,misconfig,secret",
                    "--exit-code",
                    "0",
                    "--format",
                    "json",
                    "--output",
                    str(trivy_path),
                    str(ROOT),
                ],
                trivy_path,
            )
            print(f"Static scanner reports collected in {REPORTS}")
            return 0

        if stage == "image":
            trivy_exe = shutil.which("trivy")
            image_ref = os.getenv("IMAGE_REF")
            if not trivy_exe or not image_ref:
                raise RuntimeError("Trivy and IMAGE_REF are required for the image scan")
            run_scanner(
                "Trivy image",
                [
                    trivy_exe,
                    "image",
                    "--scanners",
                    "vuln,license,misconfig,secret",
                    "--image-config-scanners",
                    "misconfig,secret",
                    "--exit-code",
                    "0",
                    "--format",
                    "json",
                    "--output",
                    str(trivy_image_path),
                    image_ref,
                ],
                trivy_image_path,
            )
            print(f"Trivy image report collected in {trivy_image_path}")
            return 0

        if stage != "gate":
            raise RuntimeError("SECURITY_SCAN_STAGE must be static, image, or gate")
        mode = os.getenv("SECURITY_GATE_MODE", "audit").strip().lower()
        if mode not in {"audit", "block"}:
            raise RuntimeError("SECURITY_GATE_MODE must be 'audit' or 'block'")
        zap_report_value = os.getenv("ZAP_REPORT_PATH")
        if not zap_report_value:
            raise RuntimeError("ZAP_REPORT_PATH is required for the final quality gate")
        zap_report_path = Path(zap_report_value)
        gitleaks = read_report("Gitleaks", gitleaks_path)
        semgrep = read_report("Semgrep", semgrep_path)
        bandit = read_report("Bandit", bandit_path)
        trivy = read_report("Trivy filesystem", trivy_path)
        trivy_image = read_report("Trivy image", trivy_image_path)
        zap = read_report("ZAP", zap_report_path)
        counts = analyze_reports(gitleaks, semgrep, bandit, trivy, trivy_image, zap)
    except (RuntimeError, ValueError) as error:
        print(f"Security scan failed: {error}", file=sys.stderr)
        return 2

    print(f"Security gate mode: {mode}")
    print(
        "Findings by severity: "
        + ", ".join(f"{level}={count}" for level, count in counts["severity_counts"].items())
    )
    summary_path = os.getenv("GITHUB_STEP_SUMMARY")
    if summary_path:
        summary = (
            "\n### Résultats du contrôle de sécurité\n\n"
            "| Sévérité | Nombre |\n| --- | ---: |\n"
            + "".join(
                f"| {level.capitalize()} | {count} |\n"
                for level, count in counts["severity_counts"].items()
            )
            + f"\nMode de gate : `{mode}`. Secrets détectés : {counts['secrets']}.\n"
        )
        summary += "\n\n### Détails Trivy High/Critical (doublons exacts retirés)\n\n"
        summary += trivy_high_detail_summary([trivy, trivy_image]) + "\n"
        with Path(summary_path).open("a", encoding="utf-8") as summary_file:
            summary_file.write(summary)
    print(
        "Findings: "
        f"secrets={counts['secrets']}, "
        f"Semgrep={counts['semgrep']} (high/critical={counts['semgrep_high_critical']}), "
        f"Bandit={counts['bandit']} (high/critical={counts['bandit_high_critical']}), "
        f"Trivy vulnerabilities={counts['trivy_vulnerabilities']} "
        f"(high/critical={counts['trivy_high_critical']}), "
        f"license findings={counts['trivy_licenses']}, "
        f"secrets={counts['trivy_secrets']}, "
        f"IaC/image misconfigurations={counts['trivy_misconfigurations']}, "
        f"ZAP alerts={counts['zap_alerts']} (high/critical={counts['zap_high_critical']})"
    )
    print(f"Scanner reports: {REPORTS} (Gitleaks findings redacted)")

    if mode == "block" and (counts["secrets"] or counts["high_critical"]):
        print("Quality gate blocked the change.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
