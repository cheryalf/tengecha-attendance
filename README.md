# Tengecha High School — Biometric SMS Attendance System
## Setup & Deployment Guide

---

## QUICK START (Two Options)

### Option A: Build a standalone .EXE (Recommended for deployment)
1. Install Python 3.9+ from https://www.python.org/downloads/
   - ✅ Check **"Add Python to PATH"** during installation
2. Double-click **BUILD_EXE.bat**
3. Wait 3–5 minutes for the build to complete
4. Your EXE will be in: `dist\TengechaAttendance\TengechaAttendance.exe`
5. Copy the entire `dist\TengechaAttendance\` folder to any Windows PC
6. No Python needed on target PCs — just double-click the EXE!

### Option B: Run directly with Python (For development/testing)
1. Install Python 3.9+
2. Double-click **RUN_DIRECTLY.bat**

---

## FIRST-TIME CONFIGURATION

### 1. Student Database (students.csv)
Edit `students.csv` with your school's data:
```
id,name,parent_phone
1001,Jane Wanjiku,+254712345678
1002,John Kamau,+254723456789
```
- **id**: Must match the fingerprint ID enrolled on your ZK device
- **name**: Student's full name
- **parent_phone**: Parent's Safaricom/Airtel number in +254 format

### 2. AfricasTalking SMS Gateway
- Create a free account at https://africastalking.com
- Go to Settings → API Key
- Enter your **Username** and **API Key** in the app's "SMS Gateway Config" panel
- Click **"Apply & Re-init SMS"**
- Use **"Send Test SMS"** to verify it works

### 3. Biometric Devices (ZK fingerprint readers)
- Connect your ZK device to the same network as this PC
- Find the device's IP address (usually in device menu → Network settings)
- Click **"Add Device"** and enter the name and IP
- Default ZK port is 4370

---

## DAILY USAGE

1. Launch `TengechaAttendance.exe`
2. Click **▶ START MONITORING**
3. When a student scans their finger:
   - The event is logged with timestamp and device name
   - An SMS is automatically sent to the parent
4. Click **📋 View Today's Attendance** for a live-refreshing log
5. Click **📤 Export Date Range to CSV** to download reports

---

## FILE LOCATIONS (when running as EXE)

| File | Purpose |
|------|---------|
| `students.csv` | Student names, IDs, and parent phones |
| `devices.json` | Saved device list (auto-created) |
| `logs/attendance_YYYY-MM-DD.log` | Daily attendance log files |

---

## TROUBLESHOOTING

| Problem | Solution |
|---------|---------|
| "africastalking not installed" | Run BUILD_EXE.bat again or use RUN_DIRECTLY.bat |
| "pyzk not installed" | Same as above |
| Device shows "Offline" | Check IP address, ensure device is on same network, check firewall |
| SMS not sending | Verify AT credentials, check account balance at africastalking.com |
| .EXE won't open | Right-click → Run as Administrator |
| students.csv not found | Place it in the same folder as the .EXE |

---

## SYSTEM REQUIREMENTS

- Windows 7, 8, 10, or 11 (32-bit or 64-bit)
- Network connection (for biometric devices and SMS)
- AfricasTalking account with SMS bundle

---

*Tengecha High School Biometric SMS System — Built with Python + tkinter + pyzk*
