import os
import shutil
import logging
import uuid
from github import Github
from fastapi.concurrency import run_in_threadpool
from src.config_loader import settings
from src.analyzer import analyzer
from src.executor import run_headless_codex_fix

logger = logging.getLogger("github_service")


class GitHubWorkflowService:

    def __init__(self):
        self.client = Github(settings.github_token, lazy=True)

    def _execute_local_fix_pipeline(self, payload: dict) -> None:
        """Core pipeline: clones code, runs analyzer + Codex executor, pushes PR."""
        repo_fullname = payload["repository"]["full_name"]
        repo = self.client.get_repo(repo_fullname)

        # Download raw workflow run console failure logs (simulated context)
        failed_run_logs = (
            "AssertionError: Expected result 100 but got 0. "
            "File src/math_utils.py, Line 15, in calculate_yield."
        )

        # 1. Analyze with GPT-5.6
        diagnostic = analyzer.analyze_failure(failed_run_logs)

        # 2. Local sandbox directory generation
        temp_id = str(uuid.uuid4())[:8]
        sandbox_path = f"C:\\temp\\sentinel_sandbox_{temp_id}"
        os.makedirs(sandbox_path, exist_ok=True)

        try:
            # Clone repository
            logger.info(f"Cloning workspace to {sandbox_path}")
            clone_url = repo.clone_url.replace(
                "https://", f"https://{settings.github_token}@"
            )
            os.system(f"git clone {clone_url} {sandbox_path}")

            # Create fix branch
            branch_name = f"sentinel/fix-{temp_id}"
            os.system(f"git -C {sandbox_path} checkout -b {branch_name}")

            # 3. Run Codex CLI to fix the code
            codex_result = run_headless_codex_fix(sandbox_path, diagnostic)

            if codex_result["success"]:
                logger.info("Codex successfully healed code workspace.")
                # Commit and push
                os.system(f"git -C {sandbox_path} add .")
                os.system(
                    f'git -C {sandbox_path} commit -m "auto: self-healed error via Codex"'
                )
                os.system(
                    f"git -C {sandbox_path} push origin {branch_name} --force"
                )

                # Create Pull Request
                pr_body = (
                    f"### Codex Sentinel Autonomous Fix Report\n\n"
                    f"- **Diagnostic ID**: {temp_id}\n"
                    f"- **Codex Session ID**: `{codex_result['session_id']}`\n\n"
                    f"**Prescribed Action**: {diagnostic.get('prescription')}"
                )
                repo.create_pull(
                    title=f"[Sentinel] Auto-Fix CI Error",
                    body=pr_body,
                    head=branch_name,
                    base="main",
                )
                logger.info("PR published successfully!")

        finally:
            # Cleanup local disk storage
            shutil.rmtree(sandbox_path, ignore_errors=True)

    async def run_pipeline(self, payload: dict) -> None:
        """Asynchronously triggers the heavy synchronous thread pool workflow."""
        await run_in_threadpool(self._execute_local_fix_pipeline, payload)


github_workflow = GitHubWorkflowService()