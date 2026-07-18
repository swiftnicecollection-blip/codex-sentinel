import subprocess
import logging
import re
import os

logger = logging.getLogger("executor")


def run_headless_codex_fix(repo_dir: str, diagnostic: dict) -> dict:
    """Spawns non-interactive Codex execution and extracts the session ID."""
    logger.info("Spawning autonomous Codex execution run...")

    prompt = f"""
    You are Codex Sentinel. Fix the codebase bug using this diagnostic payload:
    - TARGET FILE: {diagnostic.get('file_path')}
    - LINE ERROR: {diagnostic.get('line_number')}
    - ERROR: {diagnostic.get('error_message')}
    - PRESCRIPTION: {diagnostic.get('prescription')}

    Instructions:
    1. Locate the file and apply the patch.
    2. Run tests locally to verify compilation and test suite success.
    """

    prompt_path = os.path.join(repo_dir, ".codex_action_prompt.txt")
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(prompt)

    session_id = "LOCAL_SANDBOX"
    terminal_logs = []

    try:
        # Run in headless execution mode
        process = subprocess.Popen(
            f"codex exec --json -m gpt-5.4-mini < .codex_action_prompt.txt",
            cwd=repo_dir,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        for line in iter(process.stdout.readline, ""):
            terminal_logs.append(line)
            # Match UUID Session ID format required for hackathon submission
            match = re.search(r"session id:\s*([a-fA-F0-9-]{36})", line, re.IGNORECASE)
            if match:
                session_id = match.group(1)
                logger.info(f"Captured Active Codex Session ID: {session_id}")

        process.stdout.close()
        return_code = process.wait()

        # Clean up local prompt
        if os.path.exists(prompt_path):
            os.remove(prompt_path)

        return {
            "session_id": session_id,
            "success": return_code == 0,
            "log": "".join(terminal_logs),
        }

    except Exception as e:
        logger.error(f"Execution error running Codex: {e}")
        return {"session_id": session_id, "success": False, "log": str(e)}