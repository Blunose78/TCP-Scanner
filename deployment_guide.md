# Comprehensive Git-Based Deployment Guide

Because the Ingot Scanner now lives natively in Git (`https://github.com/Blunose78/TCP-Scanner`), deploying to *any* environment instantly synchronizes via version control. 

This guide details exactly how to deploy the raw TCP server strictly utilizing `git` command-line flows across various major infrastructure platforms.

---

## 1. Cloud Virtual Machines (AWS EC2 / DigitalOcean / Google Compute)

Deploying to an Ubuntu/Debian Linux VM is the most common industry standard for raw TCP socket applications due to high stability and granular networking control.

**Step 1: Clone the Repository via Git**
SSH into your remote VM instance and pull the code directly from the main branch:
```bash
sudo apt update && sudo apt install git python3 -y
cd /opt
sudo git clone https://github.com/Blunose78/TCP-Scanner.git
cd TCP-Scanner
```

**Step 2: Daemonize the Process**
You must persist the server so it outlives your SSH terminal session.
```bash
sudo cat <<EOF > /etc/systemd/system/ingotscanner.service
[Unit]
Description=Ingot Scanner TCP Server
After=network.target

[Service]
ExecStart=/usr/bin/python3 /opt/TCP-Scanner/ingotscanner.py
Restart=always
WorkingDirectory=/opt/TCP-Scanner/
User=root

[Install]
WantedBy=multi-user.target
EOF
```

**Step 3: Enable and Start**
```bash
sudo systemctl enable ingotscanner
sudo systemctl start ingotscanner
```

**To Deploy Future Updates:**
Whenever you modify code locally and `git push` to GitHub, executing this single line on the server updates production instantly:
`cd /opt/TCP-Scanner && sudo git pull origin main && sudo systemctl restart ingotscanner`

---

## 2. Docker / Containerized Environments (AWS ECS / Azure Container Apps)

If you are using modern environments that mandate Docker containers, you can map the Git repository directly into a deployment image.

**Step 1: Create a `Dockerfile`**
Commit a file named `Dockerfile` to your Git repository:

```dockerfile
# Use a lightweight Python footprint
FROM python:3.11-slim

# Install git securely to pull the proprietary code
RUN apt-get update && apt-get install -y git

# Pull the repository and set the working directory
RUN git clone https://github.com/Blunose78/TCP-Scanner.git /app
WORKDIR /app

# Open the scanner port
EXPOSE 5000

# Run the server unbuffered so docker logs capture output instantly
CMD ["python", "-u", "ingotscanner.py"]
```

**Step 2: Deploy to any Container Engine**
Building this container automatically executes a `git clone` natively during the build phase:
```bash
docker build -t ingot-scanner .
docker run -d -p 5000:5000 --name scanner_instance ingot-scanner
```

---

## 3. Platform as a Service (Heroku / DigitalOcean App Platform)

PaaS providers use heavily opinionated "Git Push to Deploy" pipelines. Because the project is already a Git repository, you can push the codebase straight to the cloud router.

**Step 1: Create a `Procfile`**
PaaS routers require a `Procfile` to know what to execute. Commit this one-line file to GitHub:
`web: python -u ingotscanner.py`

*System Note: Heroku automatically assigns dynamic ports via the `$PORT` environment variable. To support Heroku specifically, you would need to slightly modify `config.py` to accept `os.environ.get("PORT", 5000)` instead of hardcoding `5000`.*

**Step 2: Push to Deploy**
Link your local Git repository to the provider and push:
```bash
heroku login
heroku git:remote -a my-ingot-scanner-app
git push heroku main
```
The PaaS detects the Python files, spins up the server, mapping its enterprise load balancers exclusively to your open socket.

---

## 4. Windows Server (Azure VM / On-Premise)

If the warehouse operates internally on isolated Windows Server architectures (or requires a dedicated local PC on the floor):

**Step 1: Clone the Codebase via Git**
Open PowerShell as an Administrator:
```powershell
Set-Location C:\
git clone https://github.com/Blunose78/TCP-Scanner.git
Set-Location C:\TCP-Scanner
```

**Step 2: Register as a Background Windows Service**
Download NSSM (Non-Sucking Service Manager) to automatically restart the Python script if the Windows box reboots:
```powershell
nssm install IngotScanner "C:\Program Files\Python312\python.exe" "C:\TCP-Scanner\ingotscanner.py"
nssm set IngotScanner AppDirectory "C:\TCP-Scanner"
nssm start IngotScanner
```

**To Deploy Future Updates:**
Just like Linux, pulling from Git takes seconds:
```powershell
Set-Location C:\TCP-Scanner
git pull origin main
Restart-Service IngotScanner
```
