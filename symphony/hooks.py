"""symphony/hooks.py — Shell hook executor with timeout."""
from __future__ import annotations

import asyncio
import logging

log = logging.getLogger("symphony")


async def run_hook(
    name: str,
    script: str | None,
    cwd: str,
    timeout_ms: int = 60000,
) -> bool:
    """Run a shell hook script. Returns True on success, False on failure."""
    if not script or not script.strip():
        return True

    log.info(f"hook:{name} starting in {cwd}")
    try:
        proc = await asyncio.create_subprocess_exec(
            "bash", "-lc", script,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        timeout_s = max(timeout_ms / 1000, 1)
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout_s)

        if proc.returncode != 0:
            log.error(f"hook:{name} failed (rc={proc.returncode}): {stderr.decode()[:500]}")
            return False

        log.info(f"hook:{name} completed")
        return True

    except asyncio.TimeoutError:
        log.error(f"hook:{name} timed out after {timeout_ms}ms")
        proc.kill()
        return False
    except Exception as e:
        log.error(f"hook:{name} error: {e}")
        return False
