"""Phase 5 Adversarial Process Termination & Buffer Draining Test Suite.

Proves:
1. SIGTERM-ignoring subprocesses are terminated via escalating SIGKILL without hanging.
2. Grandchild processes spawned inside process groups are fully terminated upon timeout.
3. High-volume stdout/stderr (>2MB) is streamed and drained without pipe buffer deadlocks.
"""

import os
import sys
import tempfile

import pytest

from reconx.core.jobs.process_manager import ProcessManager


@pytest.mark.asyncio
async def test_sigterm_ignoring_process_killed_via_sigkill():
    """Verify that a subprocess explicitly ignoring SIGTERM is terminated by SIGKILL escalation."""
    # Script that ignores SIGTERM and tries to sleep forever
    script = """
import signal, time, sys
signal.signal(signal.SIGTERM, signal.SIG_IGN)
sys.stdout.write("STARTED\\n")
sys.stdout.flush()
while True:
    time.sleep(0.1)
"""
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(script)
        script_path = f.name

    try:
        cmd = [sys.executable, script_path]
        # Set short timeout of 0.5s
        res = await ProcessManager.run_command(command=cmd, timeout=0.5)

        assert res.timed_out is True
        # On Linux, SIGKILL results in return code -9 (-signal.SIGKILL)
        assert res.exit_code in (-9, 137, -15)
        assert "STARTED" in res.stdout
    finally:
        if os.path.exists(script_path):
            os.remove(script_path)


@pytest.mark.asyncio
async def test_grandchild_process_tree_termination():
    """Verify that child processes spawning grandchildren are cleanly killed upon timeout."""
    script = """
import subprocess, sys, time
# Spawn a detached child process
p = subprocess.Popen([sys.executable, "-c", "import time; [time.sleep(0.1) for _ in range(1000)]"])
sys.stdout.write(f"CHILD_PID:{p.pid}\\n")
sys.stdout.flush()
while True:
    time.sleep(0.1)
"""
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(script)
        script_path = f.name

    try:
        cmd = [sys.executable, script_path]
        res = await ProcessManager.run_command(command=cmd, timeout=0.5)

        assert res.timed_out is True
        assert "CHILD_PID:" in res.stdout
        child_pid_str = res.stdout.split("CHILD_PID:")[1].split()[0]
        child_pid = int(child_pid_str)

        # Allow OS 0.5s to reap processes
        import asyncio

        await asyncio.sleep(0.5)

        # Check that grandchild process no longer exists
        try:
            os.kill(child_pid, 0)
            is_alive = True
        except (ProcessLookupError, PermissionError):
            is_alive = False

        assert not is_alive, f"Grandchild process {child_pid} survived process group termination!"
    finally:
        if os.path.exists(script_path):
            os.remove(script_path)


@pytest.mark.asyncio
async def test_high_throughput_pipe_draining_no_deadlock():
    """Verify that a process outputting >2MB of text never deadlocks on OS pipe buffers (default 64KB)."""
    # 2.5 MB stdout payload
    target_lines = 50000
    script = f"""
import sys
line = "A" * 50 + "\\n"
for _ in range({target_lines}):
    sys.stdout.write(line)
sys.stdout.flush()
"""
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(script)
        script_path = f.name

    try:
        cmd = [sys.executable, script_path]
        # Timeout 10s is plenty if not deadlocked; deadlocked pipe would exceed 10s
        res = await ProcessManager.run_command(command=cmd, timeout=10.0)

        assert res.timed_out is False
        assert res.exit_code == 0
        total_chars = len(res.stdout)
        # 50,000 * 51 chars = ~2.55 MB
        assert total_chars >= 2_000_000, f"Expected >2MB stdout, got {total_chars} bytes"
    finally:
        if os.path.exists(script_path):
            os.remove(script_path)
