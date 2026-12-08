# Deauth_Tool

A desktop tool for detecting wireless (Wi-Fi) devices — including hidden/spy cameras — and performing deauthentication against selected targets. Built as a Final Year Project.

The tool wraps the `aircrack-ng` suite (`airmon-ng`, `airodump-ng`, `aireplay-ng`) behind a Python/Tkinter GUI, enriches captured MAC addresses with vendor (OUI) and device-type lookups, maintains a blacklist of manufacturers, and logs deauth activity.

## Features

- Scan nearby access points and stations with `airodump-ng`
- Resolve device vendor via the IEEE OUI database and classify device types
- Flag devices from blacklisted manufacturers
- Store discovered MAC addresses in a local SQLite database (`camera_system.db`)
- Send targeted deauthentication frames with `aireplay-ng`
- Activity logging (`deauth_log.log`)

## Project structure

| File | Purpose |
|------|---------|
| `start_UI.py` | Entry point (must run as root). Prepares monitor mode and downloads lookup data. |
| `start_func.py` | Helpers: start airmon, download OUI / blacklist / device-type data. |
| `main_UI.py` | Main Tkinter interface, SQLite storage, scan/detection logic. |
| `airodump_script.py` | `airodump-ng` wrapper and capture CSV parsing. |
| `aireplay_script.py` | `aireplay-ng` deauth wrapper and logging. |
| `config.py` | Paths, data-source URLs, and runtime configuration. |

## Requirements

- Linux with the `aircrack-ng` suite installed (developed/tested on Kali Linux)
- A wireless adapter that supports monitor mode and packet injection
- Python 3 with `pandas` (plus the standard library `tkinter`, `sqlite3`)
- Root privileges (the tool switches the adapter into monitor mode)

## Usage

```bash
sudo python3 start_UI.py
```

On first run the tool downloads the OUI database, the manufacturer blacklist, and the device-type classification file, then launches the main interface.

## ⚠️ Legal / ethical notice

This project was developed for educational and research purposes as part of a cybersecurity course. Deauthentication transmits frames that disrupt wireless communications, and doing so on networks or devices you do not own or lack explicit written permission to test may be illegal in your jurisdiction. **Use it only on your own equipment or with proper authorization.** The authors accept no liability for misuse.
