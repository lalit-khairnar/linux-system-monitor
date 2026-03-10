# Linux System Monitor

A Python-based system monitoring tool that tracks CPU, memory, disk usage, and running processes. Logs all data and raises alerts when configurable thresholds are breached — ideal for application support and infrastructure monitoring.

## Features
- Real-time CPU, memory, and disk usage tracking
- Top 5 processes by CPU consumption
- Threshold-based alerting (CPU > 85%, Memory > 80%, Disk > 90%)
- Continuous monitoring with configurable interval
- All data logged to a persistent log file
- Works with or without `psutil` (falls back to `/proc` and system commands)

## Usage

```bash
# Install psutil (recommended)
pip install psutil

# Run continuously every 60 seconds
python system_monitor.py

# Run once and exit
python system_monitor.py --once

# Custom interval and log file
python system_monitor.py --interval 30 --logfile /var/log/sysmonitor.log
```

## Sample Output
```
============================================================
  SYSTEM SNAPSHOT  —  2024-03-01 10:15:00
============================================================
  CPU Usage    : 23.4%
------------------------------------------------------------
  Memory       : 3200 MB used / 8192 MB total  (39.1%)
  Free Memory  : 4992 MB
------------------------------------------------------------
  Disk (/)     : 45.2 GB used / 100.0 GB total  (45.2%)
  Free Disk    : 54.8 GB
------------------------------------------------------------
  TOP PROCESSES BY CPU
    PID 1234    CPU: 12.3%  MEM: 2.1%   python3
    PID 5678    CPU: 5.1%   MEM: 1.4%   java
```

## Requirements
- Python 3.8+
- `psutil` (optional but recommended): `pip install psutil`

## Skills Demonstrated
- Linux system internals (`/proc/stat`, `/proc/meminfo`)
- Python scripting and subprocess management
- Threshold monitoring and alerting logic
- Logging and continuous process execution
