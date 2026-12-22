# Python-Assisted pfSense Detection and Response

**A small Python lab prototype that monitors web-server activity and asks a pfSense firewall to block suspicious source addresses.**

This repository contains a proof-of-concept response script from a wider pfSense security experiment. It combines request-rate monitoring with connection-count checks to demonstrate how host-side signals can trigger firewall actions.

## What it does

The script monitors an Apache access log and checks active TCP connections on port 80.

| Detection path | Current behaviour |
| --- | --- |
| HTTP request spike | Counts requests per source IP in a one-second window. More than 1,000 requests in the window triggers the HTTP-flood response. |
| Slowloris-style connection spike | Counts connections reported for port 80. More than 50 connections from a source triggers the connection-based response. |

When a source is selected for blocking, the script:

1. Connects to the configured pfSense host over SSH.
2. Runs pfSense's `easyrule block wan` command and clears matching firewall states with `pfctl -k`.
3. Attempts to terminate matching local connections with `ss -K`.
4. Adds the source address to an in-memory set to avoid repeatedly issuing the same block command during that process run.

## Detection and response flow

```text
Apache access log ──► Per-IP request counter ──► HTTP-flood threshold
                                                   │
                                                   ▼
                                            block source via SSH
                                                   ▲
                                                   │
Port 80 sockets ──► Connection count ──► Slowloris threshold
```

## Technology and environment

- Python 3
- Apache access log monitoring
- Linux networking tools: `netstat`, `ss`, `awk`
- SSH-based administration of pfSense
- pfSense firewall rule and state-management commands

The script uses Python's standard library; the supporting operating-system utilities and SSH access must be available on the monitoring host.

## Configuration

The current values are defined near the top of `main.py`. Review and adapt them to the lab before running:

- `LOG_FILE` — path to the Apache access log.
- `PFSENSE_IP` and `PFSENSE_USER` — firewall management endpoint and SSH account.
- `THRESHOLD_RPS` — request threshold per source and time window.
- `THRESHOLD_CONN` — concurrent-connection threshold.
- `WINDOW_SIZE` — request-count window in seconds.

The script also expects the SSH key path referenced by `block_ip()` to exist and have the required permissions.

## Run in an isolated lab

1. Configure the log path and pfSense SSH details in `main.py`.
2. Confirm that the monitoring host can read the Apache log and run the required networking commands.
3. Confirm SSH connectivity to pfSense and verify that the account is permitted to manage firewall rules.
4. Review the thresholds against normal traffic in the test environment.
5. Start the monitor:

```bash
python3 main.py
```

Run it with only the privileges required for log access and local connection management.

## Limitations and security considerations

This is an experimental script, **not a production intrusion-prevention system**.

- Detection relies on fixed thresholds; legitimate traffic bursts can trigger false positives.
- The blocked-address set is held in memory and is lost when the process restarts.
- The script does not implement a timed unblock or a persistent block-state database.
- Firewall address, user, log path and SSH key path are configured in source code and must be adapted before use.
- The current SSH command disables host-key checking and invokes shell commands. Replace that approach with verified host keys and safer argument handling before using the script outside an isolated lab.
- The repository contains the controller script only; it does not include a complete pfSense configuration, HAProxy deployment or load-test dataset.

The project is intended to demonstrate a basic integration between log-based detection, socket inspection and firewall response. Threshold tuning, robust parsing, audit logging and safe command execution are natural areas for further development.