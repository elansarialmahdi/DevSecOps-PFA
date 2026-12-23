"""Intentionally insecure endpoints for the isolated CI security demonstration.

Never merge this file into main or deploy it outside the loopback-only lab.
The hard-coded token is deliberately fake and exists only to exercise Gitleaks.
The shell command is deliberately injectable and exists only to exercise SAST.
"""

import subprocess

from fastapi import APIRouter

router = APIRouter()

# Deliberately fake; not a credential and not valid for GitHub authentication.
DEMO_GITHUB_TOKEN = "ghp_1234567890abcdef1234567890abcdef1234"


@router.get("/api/demo/ping")
def vulnerable_ping(host: str) -> dict[str, str]:
    """Deliberately pass user input to a shell for the isolated demo."""
    result = subprocess.run(
        f"ping -c 1 {host}",
        shell=True,
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    return {"output": result.stdout[:200]}
