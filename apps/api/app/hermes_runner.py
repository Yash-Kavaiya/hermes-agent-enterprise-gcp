"""Hermes session runner.

Supports two modes:
  mock  — safe local mode, simulates output without calling Hermes CLI
  cli   — production mode, calls Hermes CLI per approved session
"""
import asyncio
import subprocess
import json
from datetime import datetime
from typing import Optional
import structlog

from app.config import settings

log = structlog.get_logger()


async def run_session(
    session_id: str,
    prompt: str,
    capabilities: list[str],
    employee_email: str,
    metadata: dict,
) -> tuple[str, Optional[str]]:
    """
    Returns (output, error).
    output is the agent response text.
    error is set if something failed.
    """
    if settings.hermes_execution_mode == "mock":
        return await _mock_run(session_id, prompt, capabilities, employee_email)
    else:
        return await _cli_run(session_id, prompt, capabilities, employee_email, metadata)


async def _mock_run(session_id, prompt, capabilities, employee_email):
    log.info("mock_run_start", session_id=session_id, employee=employee_email)
    await asyncio.sleep(2)  # simulate agent thinking
    output = (
        f"[MOCK HERMES OUTPUT]\n"
        f"Session: {session_id}\n"
        f"Employee: {employee_email}\n"
        f"Capabilities: {', '.join(capabilities) if capabilities else 'none'}\n\n"
        f"Processed prompt: {prompt[:200]}{'...' if len(prompt) > 200 else ''}\n\n"
        f"This is a mock output. Set HERMES_EXECUTION_MODE=cli for real Hermes execution."
    )
    log.info("mock_run_complete", session_id=session_id)
    return output, None


async def _cli_run(session_id, prompt, capabilities, employee_email, metadata):
    log.info("cli_run_start", session_id=session_id, employee=employee_email)
    try:
        env_input = {
            "prompt": prompt,
            "capabilities": capabilities,
            "employee_email": employee_email,
            "session_id": session_id,
        }
        # Run hermes CLI — adjust this to your actual Hermes invocation
        cmd = ["hermes", "run", "--json-input", json.dumps(env_input)]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env={
                "HERMES_MODEL_PROVIDER": settings.hermes_model_provider,
                "HERMES_MODEL_NAME": settings.hermes_model_name,
            },
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=300)
        if proc.returncode != 0:
            error_text = stderr.decode()
            log.error("cli_run_failed", session_id=session_id, returncode=proc.returncode, stderr=error_text[:500])
            return "", f"Hermes CLI exited with code {proc.returncode}: {error_text[:500]}"
        log.info("cli_run_complete", session_id=session_id)
        return stdout.decode(), None
    except asyncio.TimeoutError:
        log.error("cli_run_timeout", session_id=session_id)
        return "", "Session timed out after 300 seconds"
    except Exception as e:
        log.error("cli_run_error", session_id=session_id, error=str(e))
        return "", str(e)
