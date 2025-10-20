import time
import re
import os
import sys
import socket
from influxdb import InfluxDBClient
from statistics import mean

RESULTS_DIR = "./target/gatling"
AGGREGATION_INTERVAL = 5

INFLUX_HOST = "localhost"
INFLUX_PORT = 8086
INFLUX_DB = "gatlingdb"


NODE_NAME = sys.argv[1]
# NODE_NAME = socket.gethostname()


client = InfluxDBClient(
    host=INFLUX_HOST,
    port=INFLUX_PORT,
    database=INFLUX_DB
)


def get_latest_simulation_log():
    if not os.path.exists(RESULTS_DIR):
        return None

    dirs = [
        os.path.join(RESULTS_DIR, d)
        for d in os.listdir(RESULTS_DIR)
        if os.path.isdir(os.path.join(RESULTS_DIR, d))
    ]
    if not dirs:
        return None

    latest_dir = max(dirs, key=os.path.getmtime)
    log_path = os.path.join(latest_dir, "simulation.log")

    if os.path.exists(log_path):
        return log_path
    else:
        return None


def wait_for_simulation_log(poll_interval=2):
    while True:
        path = get_latest_simulation_log()
        if path:
            print(f"[INFO] Найден simulation.log: {path}")
            return path
        print(f"[WAIT] Ищу simulation.log в {RESULTS_DIR} ...")
        time.sleep(poll_interval)


def follow(filepath):
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        f.seek(0, 2)  # перейти в конец файла
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.1)
                continue
            yield line.strip()

request_re = re.compile(r"^REQUEST\s+(.*?)\s+(\d+)\s+(\d+)\s+(OK|KO)(?:\s+(.*))?$")

def main():
    LOG_FILE = wait_for_simulation_log()
    lines_buffer = []
    last_flush_time = time.time()

    for line in follow(LOG_FILE):
        lines_buffer.append(line)
        now = time.time()
        if now - last_flush_time >= AGGREGATION_INTERVAL:
            process_buffer(lines_buffer)
            lines_buffer.clear()
            last_flush_time = now


def percentile(data, p):
    if not data:
        return 0
    data = sorted(data)
    k = int(len(data) * p)
    k = min(max(k, 0), len(data) - 1)
    return data[k]


def process_buffer(lines):
    if not lines:
        return

    stats = {}
    errors = []

    for line in lines:
        # REQUEST
        m = request_re.match(line)
        if m:
            req_name = m.group(1).strip()
            start = int(m.group(2))
            end = int(m.group(3))
            status = m.group(4)
            error_text = m.group(5) if m.group(5) else None
            latency = end - start

            stats.setdefault((req_name, status), []).append(latency)

            if status == "KO" and error_text:
                errors.append({
                    "measurement": "request_errors",
                    "tags": {
                        "name": req_name,
                        "node": NODE_NAME,
                        "error_text": error_text
                    },
                    "fields": {
                        "count": 1
                    },
                    "time": end
                })
            continue


    points = []

    for (req_name, status), latencies in stats.items():
        if not latencies:
            continue

        avg_latency = mean(latencies)
        min_latency = min(latencies)
        max_latency = max(latencies)
        p50 = percentile(latencies, 0.50)
        p90 = percentile(latencies, 0.90)
        p95 = percentile(latencies, 0.95)

        point = {
            "measurement": "requests",
            "tags": {
                "name": req_name,
                "status": status,
                "node": NODE_NAME
            },
            "fields": {
                "count": len(latencies),
                "latency_avg": float(avg_latency),
                "latency_min": float(min_latency),
                "latency_max": float(max_latency),
                "latency_p50": float(p50),
                "latency_p90": float(p90),
                "latency_p95": float(p95)
            },
            "time": int(time.time() * 1000)
        }
        points.append(point)

    points.extend(errors)

    if points:
        try:
            client.write_points(points, time_precision='ms')
        except Exception as e:
            print(f"[ERROR] Write to Influx failed: {e}")


if __name__ == "__main__":
    main()