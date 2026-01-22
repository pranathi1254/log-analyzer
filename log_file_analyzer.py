"""
Log File Analyzer for IT Operations
Author: Student
Description:
Processes large server log files and generates actionable insights.
"""

import re
import logging
from collections import defaultdict
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime

# ==================================================
# LOGGING CONFIGURATION
# ==================================================
logging.basicConfig(
    filename="log_analyzer.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ==================================================
# REGEX PATTERN (COMMON LOG FORMAT)
# ==================================================
LOG_PATTERN = re.compile(
    r'(?P<ip>\d+\.\d+\.\d+\.\d+)\s+-\s+-\s+\[(?P<time>.*?)\]\s+"(?P<method>GET|POST|PUT|DELETE)\s+(?P<endpoint>.*?)\s+HTTP.*?"\s+(?P<status>\d{3})'
)

# ==================================================
# ANALYZER CLASS
# ==================================================
class LogFileAnalyzer:
    def __init__(self, file_path):
        self.file_path = file_path
        self.records = []

    def parse_log_file(self):
        """Reads and parses log file line by line"""
        logging.info("Log analysis started")

        with open(self.file_path, "r", encoding="utf-8", errors="ignore") as file:
            for line_no, line in enumerate(file, start=1):
                try:
                    match = LOG_PATTERN.search(line)
                    if match:
                        self.records.append(match.groupdict())
                    else:
                        raise ValueError("Malformed log entry")

                except Exception as e:
                    logging.warning(
                        f"Skipped line {line_no}: {str(e)} | Preview: {line[:60]}"
                    )

        logging.info("Log analysis completed")

    def analyze(self):
        """Uses Pandas for aggregation"""
        df = pd.DataFrame(self.records)

        df["status"] = df["status"].astype(int)

        total_requests = len(df)
        error_df = df[df["status"] >= 400]
        total_errors = len(error_df)

        error_frequency = error_df["status"].value_counts().to_dict()
        top_ips = error_df["ip"].value_counts().head(5)

        summary = {
            "Total Requests": total_requests,
            "Total Errors": total_errors,
            "Error Frequency": error_frequency,
            "Top 5 Error IPs": top_ips.to_dict()
        }

        return df, summary

    def visualize(self, df):
        """Visualizes error distribution"""
        error_counts = df[df["status"] >= 400]["status"].value_counts()

        plt.figure(figsize=(8, 5))
        error_counts.plot(kind="bar")
        plt.title("HTTP Error Code Distribution")
        plt.xlabel("Error Code")
        plt.ylabel("Count")
        plt.tight_layout()
        plt.show()

# ==================================================
# MAIN EXECUTION
# ==================================================
if __name__ == "__main__":
    analyzer = LogFileAnalyzer("server.log")

    analyzer.parse_log_file()
    df, report = analyzer.analyze()

    print("\n===== SUMMARY REPORT =====")
    for k, v in report.items():
        print(f"{k}: {v}")

    analyzer.visualize(df)
