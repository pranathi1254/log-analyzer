import time
import random
from datetime import datetime

LOG_FILE = "logs/server.log"

IPS = [
    "192.168.1.10",
    "192.168.1.11",
    "192.168.1.12",
    "10.0.0.5",
    "172.16.0.8"
]

ENDPOINTS = [
    "/login",
    "/dashboard",
    "/api/data",
    "/profile",
    "/logout"
]

METHODS = ["GET", "POST"]
STATUS_CODES = [200, 200, 200, 404, 403, 500]

print("🔁 Live log generator started (Ctrl + C to stop)")

while True:
    ip = random.choice(IPS)
    method = random.choice(METHODS)
    endpoint = random.choice(ENDPOINTS)
    status = random.choice(STATUS_CODES)

    timestamp = datetime.now().strftime("%d/%b/%Y:%H:%M:%S")
    log_line = f'{ip} - - [{timestamp}] "{method} {endpoint} HTTP/1.1" {status}\n'

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_line)

    time.sleep(1)   # generates 1 log per second
