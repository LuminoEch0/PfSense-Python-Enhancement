import time
import os
import subprocess
from collections import defaultdict
	
LOG_FILE = "/var/log/apache2/access.log"
PFSENSE_IP = "10.0.0.1"
PFSENSE_USER = "admin"
THRESHOLD_RPS = 1000 
THRESHOLD_CONN = 50  # Slowloris threshold (established connections)
WINDOW_SIZE = 1

blocked_ips = set()

def block_ip(ip, reason):
    if ip not in blocked_ips:
        print(f"--- COMMANDING PFSENSE TO BLOCK {ip} ({reason}) ---")
        local_kill = f"sudo ss -K dst {ip}"
        cmd = f"ssh -i /home/student/.ssh/id_rsa -o BatchMode=yes -o StrictHostKeyChecking=no {PFSENSE_USER}@{PFSENSE_IP} \"easyrule block wan {ip} && pfctl -k {ip}\""
        try:
            subprocess.run(cmd, shell=True, check=True)
            subprocess.run(local_kill, shell=True, check=True)
            blocked_ips.add(ip)
            print(f"+++ {ip} successfully blocked at the firewall. +++")
        except Exception as e:
            print(f"Error: {e}")

def check_slowloris():
    """Checks for too many open sockets (Slowloris)"""
    try:
        # Get count of connections per IP on port 80
        cmd = "netstat -ntu | grep :80 | awk '{print $5}' | cut -d: -f1 | sort | uniq -c"
        output = subprocess.check_output(cmd, shell=True).decode()
        for line in output.split('\n'):
            if line.strip():
                parts = line.split()
                if len(parts) == 2:
                    count, ip = parts
                    if int(count) > THRESHOLD_CONN:
                        print(f"!!! SLOWLORIS PATTERN DETECTED: {ip} !!!")
                        block_ip(ip, "Slowloris")
    except Exception as e:
        print(f"Socket Check Error: {e}")

def monitor_system():
    ip_counts = defaultdict(int)
    last_check = time.time()

    with open(LOG_FILE, "r") as f:
        f.seek(0, os.SEEK_END)
        while True:
           if time.time() - last_check > WINDOW_SIZE:
               ip_counts.clear()
               last_check = time.time()
            line = f.readline()
            
            # If no new log lines, check for Slowloris (which doesn't log)
            if not line:
                check_slowloris() # This catches the silent Slowloris attack
                time.sleep(0.1) # Small sleep to save CPU
                continue

            # Process Siege/Flood (which logs heavily)
            try:
                ip = line.split()[0]
                ip_counts[ip] += 1
                if ip_counts[ip] > THRESHOLD_RPS:
                    print(f"!!! FLOOD ATTACK DETECTED: {ip} !!!")
                    block_ip(ip, "HTTP Flood")
                    ip_counts[ip] = 0 
            except IndexError:
                continue

if __name__ == "__main__":
    print("Dual-Layer Security System Active (Logs + Sockets)...")
    monitor_system()
