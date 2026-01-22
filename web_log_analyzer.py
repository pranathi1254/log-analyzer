import re
import logging
from collections import defaultdict
from datetime import datetime

logging.basicConfig(
    filename="analyzer.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

class WebServerLogAnalyzer:
    """
    Supports logs like:
    2026-01-21 10:59:37 192.168.1.1 DELETE /index.html 403
    """

    LOG_PATTERN = re.compile(
        r"(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+"
        r"(?P<ip>\d+\.\d+\.\d+\.\d+)\s+"
        r"(?P<method>GET|POST|PUT|DELETE)\s+"
        r"(?P<endpoint>/\S+)\s+"
        r"(?P<status>\d{3})"
    )

    def __init__(self, file_path):
        self.file_path = file_path
        self.stats = defaultdict(int)
        self.errors = []
        self.lines_processed = 0
        self.successful_lines = 0

    def analyze(self):
        logging.info("Log analysis started")

        with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line_number, line in enumerate(f, start=1):
                self.lines_processed += 1
                line = line.strip()

                match = self.LOG_PATTERN.match(line)
                if not match:
                    self.errors.append({
                        "line_number": line_number,
                        "error": "Malformed log entry",
                        "line_preview": line[:200]
                    })
                    logging.warning(f"Skipped line {line_number}: Malformed log entry")
                    continue

                data = match.groupdict()
                self.successful_lines += 1

                status = int(data["status"])
                self.stats["total_requests"] += 1
                self.stats[f"status_{status}"] += 1

                if status >= 400:
                    self.stats["server_errors"] += 1

        logging.info("Log analysis completed")

        return {
            "statistics": dict(self.stats),
            "errors": self.errors,
            "summary": {
                "lines_processed": self.lines_processed,
                "successful_lines": self.successful_lines,
                "error_lines": self.lines_processed - self.successful_lines,
                "completion_time": datetime.now().isoformat()
            }
        }
