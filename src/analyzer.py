import json
import logging
from openai import OpenAI
from src.config_loader import settings

logger = logging.getLogger("analyzer")


class LogAnalyzer:

    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)

    def analyze_failure(self, raw_logs: str) -> dict:
        """Parses console logs using GPT-5.6 to locate the source file and bug."""
        logger.info("Executing GPT-5.6 log diagnostics...")

        system_instruction = (
            "You are an SRE core analyzer. Parse the raw log payload and isolate "
            "the failure. Return a JSON structure matching exactly:\n"
            '{"file_path": "path/to/buggy_file.py", "line_number": 42, '
            '"error_message": "details", "prescription": "how to fix it"}'
        )

        try:
            response = self.client.chat.completions.create(
                model="gpt-5.6",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_instruction},
                    {
                        "role": "user",
                        "content": f"Analyze this CI log trace:\n{raw_logs[:8000]}",
                    },
                ],
                temperature=0.1,
            )

            result = json.loads(response.choices[0].message.content)
            logger.info(f"GPT-5.6 Analysis complete: {result}")
            return result

        except Exception as e:
            logger.error(f"Failed analysis run: {e}", exc_info=True)
            return {
                "file_path": "unknown",
                "line_number": 0,
                "error_message": str(e),
                "prescription": "Debug manual tree execution.",
            }


analyzer = LogAnalyzer()