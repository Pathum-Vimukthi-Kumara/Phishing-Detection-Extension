# PhishGuard - Browser Phishing Detection Extension

PhishGuard is a Chrome extension that detects suspicious URLs and phishing content on web pages and emails. It uses a local Flask API to classify links and text, blocking dangerous pages and warning users before they interact.

## Features
- Real-time URL scanning via content script
- Email/text phishing classification (SGD + vectorizer)
- Block page with clear warning (`blocked.html`)
- Popup UI to check current page/link
- Local backend (`Flask`) for fast, private inference

## Architecture
- `manifest.json`: Chrome MV3 extension manifest
- `content.js`: Injected script to scan pages
- `background.js`: Service worker coordinating API calls
- `popup.html` / `popup.js`: User controls and status
- `serve_models.py`: Flask API with URL + email classifiers
- `*.pkl` + `*_metrics.json`: Pretrained models and metrics

## Requirements
- Windows with PowerShell
- Python 3.13 (installed at `C:\Users\hp\AppData\Local\Programs\Python\Python313\python.exe`)

## Quick Start

1) Install dependencies (system Python)
```powershell
cd "D:\phishing-detect-extension-master\phishing-detect-extension-master"
C:\Users\hp\AppData\Local\Programs\Python\Python313\python.exe -m pip install -r requirements.txt
```
If compilation issues occur with older pins, install compatible versions:
```powershell
C:\Users\hp\AppData\Local\Programs\Python\Python313\python.exe -m pip install flask flask-cors scikit-learn numpy pandas joblib
```

2) Run the backend API
```powershell
C:\Users\hp\AppData\Local\Programs\Python\Python313\python.exe .\serve_models.py
```
- Server runs on `http://localhost:5123`
- Health check:
```powershell
Invoke-WebRequest -Uri "http://localhost:5123/" -UseBasicParsing | Select-Object -ExpandProperty Content
```

3) Load the extension in Chrome
- Open `chrome://extensions`
- Enable Developer mode
- Click "Load unpacked" and select this folder:
  `D:\phishing-detect-extension-master\phishing-detect-extension-master`
- Pin the extension. Open popup to test.

## Usage
- Navigate to any page. The content script scans links.
- If a link is classified as suspicious, a warning appears.
- Visiting a known-bad URL shows `blocked.html` with details.

## Troubleshooting
- PowerShell "command not found" for Python:
  Use the full path: `C:\Users\hp\AppData\Local\Programs\Python\Python313\python.exe`
- Pip not recognized:
  Use `python.exe -m pip ...` as shown above.
- scikit-learn loss error:
  The project uses `loss='log_loss'` for `SGDClassifier`.

## Scripts
- Optionally create/start as a background job:
```powershell
Start-Job -Name PhishGuardServer -ScriptBlock { & "C:\Users\hp\AppData\Local\Programs\Python\Python313\python.exe" "D:\phishing-detect-extension-master\phishing-detect-extension-master\serve_models.py" }
Get-Job -Name PhishGuardServer
Receive-Job -Name PhishGuardServer -Keep
```

## Use a Separate Virtual Environment (Recommended)
Keeping project dependencies isolated avoids conflicts and makes upgrades easier.

### Create and activate venv (PowerShell)
```powershell
# Navigate to project root
cd "D:\phishing-detect-extension-master\phishing-detect-extension-master"

# Create virtual environment in .venv using system Python
C:\Users\hp\AppData\Local\Programs\Python\Python313\python.exe -m venv .venv

# Activate the venv (PowerShell)
.\.venv\Scripts\Activate.ps1

# Verify Python path now points to the venv
python --version
python -c "import sys; print(sys.executable)"

# Install requirements inside the venv
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Run the backend server inside the venv
python .\serve_models.py
```

### Deactivate venv
```powershell
deactivate
```

### Notes
- If `Activate.ps1` is blocked by execution policy, allow scripts for the current user:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
- If you prefer Python 3.11 (as indicated by `runtime.txt`), ensure a Python 3.11 install is available and replace the 3.13 path accordingly.

## Author
- Made by Pathum Vimukthi

## License
- For personal/educational use.
