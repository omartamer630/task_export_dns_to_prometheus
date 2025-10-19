from prometheus_client import start_http_server, Gauge
import subprocess
import re
import time
import os
import socket

# ---- CONFIG ----
TARGET = os.getenv("PING_TARGET", "8.8.8.8")  # default target (Google DNS)
PORT = int(os.getenv("EXPORTER_PORT", "8000"))  # Prometheus scrape port

# ---- PROMETHEUS METRICS ----
latency_metric = Gauge("network_target_latency_ms", "Average ping latency to target (ms)", ["target"])
packet_loss_metric = Gauge("network_target_packet_loss_percent", "Packet loss to target (%)", ["target"])
dns_resolution_time = Gauge("network_target_dns_resolution_ms", "DNS resolution latency (ms)", ["target"])

# ---- FUNCTIONS ----
def ping_target(target: str, count: int = 3):
    """Ping target and extract average latency + packet loss."""
    try:
        output = subprocess.check_output(["ping", "-c", str(count), target], stderr=subprocess.STDOUT).decode()
        avg = re.search(r"rtt min/avg/max/mdev = [\d\.]+/([\d\.]+)/", output)
        loss = re.search(r"(\d+)% packet loss", output)
        avg_latency = float(avg.group(1)) if avg else 0
        loss_percent = float(loss.group(1)) if loss else 100
        return avg_latency, loss_percent
    except subprocess.CalledProcessError as e:
        # Ping failed — all packets lost
        return 0.0, 100.0
    except Exception:
        return 0.0, 100.0

def measure_dns_resolution(target: str):
    """Measure how long DNS resolution takes for the given target."""
    start = time.time()
    try:
        socket.gethostbyname(target)
        elapsed_ms = (time.time() - start) * 1000
        return elapsed_ms
    except socket.gaierror:
        return -1.0

# ---- MAIN LOOP ----
if __name__ == "__main__":
    print(f"Starting network target exporter on port {PORT}, monitoring target: {TARGET}")
    start_http_server(PORT)
    
    while True:
        latency, loss = ping_target(TARGET)
        dns_time = measure_dns_resolution(TARGET)
        
        latency_metric.labels(target=TARGET).set(latency)
        packet_loss_metric.labels(target=TARGET).set(loss)
        dns_resolution_time.labels(target=TARGET).set(dns_time)
        
        print(f"[{time.strftime('%H:%M:%S')}] Target: {TARGET} | Latency: {latency} ms | Loss: {loss}% | DNS: {dns_time} ms")
        time.sleep(10)
