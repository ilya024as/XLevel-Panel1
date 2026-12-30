# XGPT AUTOMOUSE — Device-Side Execution Plan (POCO X7 Pro)

**Target Device:** POCO X7 Pro · Android 14/15 (HyperOS) · Non-Rooted  

---

## 1. Execution Sequence for Physical Android Device

### Step 1: Open Termux on POCO X7 Pro
Ensure Termux is installed from F-Droid (not Google Play Store).

### Step 2: Run the One-Line Bootstrap
```bash
mkdir -p ~/work && cd ~/work && \
git clone https://github.com/ilya024as/XLevel-Panel1.git repo_tmp && \
cp -r repo_tmp/XGPT-AUTOMOUSE . && \
rm -rf repo_tmp && \
cd ~/work/XGPT-AUTOMOUSE && \
./installer/bootstrap-termux.sh
```

### Step 3: Start the Daemon
```bash
xgpt start
```

### Step 4: Open the Cyber Glass Dashboard
In Chrome, Firefox, or Brave on the phone, navigate to:
```text
http://127.0.0.1:8080
```

### Step 5: Run Device Diagnostics
```bash
xgpt doctor
```
Copy the terminal output to verify Shizuku, ADB, and architecture status without exposing any private credentials.
