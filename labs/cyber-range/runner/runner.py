from __future__ import annotations

import subprocess
from pathlib import Path
from threading import RLock

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="NetOps Lab Isolated Linux Runner", version="0.1.0")
LAB_DIR = Path("/tmp/netops-lab")
AUTH_LOG = LAB_DIR / "auth.log"
SSH_CONFIG = LAB_DIR / "sshd_config"
HOST_KEY = LAB_DIR / "ssh_host_ed25519_key"
_lock = RLock()

BASELINE_AUTH_LOG = """Dec 14 08:14:02 lab-host sshd[2101]: Failed password for invalid user deploy from 198.51.100.24 port 51102 ssh2
Dec 14 08:14:08 lab-host sshd[2102]: Failed password for invalid user deploy from 198.51.100.24 port 51108 ssh2
Dec 14 08:14:15 lab-host sshd[2103]: Failed password for invalid user admin from 198.51.100.24 port 51116 ssh2
Dec 14 08:15:01 lab-host sshd[2110]: Accepted publickey for ops from 203.0.113.12 port 60221 ssh2
Dec 14 08:15:10 lab-host sshd[2112]: error: maximum authentication attempts exceeded for invalid user deploy from 198.51.100.24
"""

BASELINE_SSH_CONFIG = f"""Port 2222
ListenAddress 127.0.0.1
HostKey {HOST_KEY}
PermitRootLogin yes
PasswordAuthentication yes
PubkeyAuthentication yes
KbdInteractiveAuthentication no
UsePAM no
PidFile {LAB_DIR / "sshd.pid"}
"""

HARDENED_SSH_CONFIG = f"""Port 2222
ListenAddress 127.0.0.1
HostKey {HOST_KEY}
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
KbdInteractiveAuthentication no
UsePAM no
PidFile {LAB_DIR / "sshd.pid"}
"""

COMMANDS = [
    {"command": "whoami", "description": "Show the current Linux user.", "description_ar": "اعرض مستخدم Linux الحالي."},
    {"command": "uname -a", "description": "Inspect the Linux kernel and system architecture.", "description_ar": "افحص نواة Linux ومعمارية النظام."},
    {"command": "ip -brief address", "description": "Inspect network interfaces in this isolated container.", "description_ar": "افحص واجهات الشبكة داخل الحاوية المعزولة."},
    {"command": "ss -tuln", "description": "List listening TCP and UDP sockets.", "description_ar": "اعرض منافذ TCP وUDP التي تستمع حاليًا."},
    {"command": "ps -eo pid,comm,args", "description": "Inspect running processes in the lab container.", "description_ar": "افحص العمليات التي تعمل داخل حاوية المختبر."},
    {"command": "cat /tmp/netops-lab/auth.log", "description": "Read the synthetic SSH authentication log.", "description_ar": "اقرأ سجل مصادقة SSH التدريبي."},
    {"command": "grep -i 'failed password' /tmp/netops-lab/auth.log", "description": "Filter failed SSH authentication events.", "description_ar": "استخرج أحداث فشل مصادقة SSH."},
    {"command": "cat /tmp/netops-lab/sshd_config", "description": "Inspect the current SSH daemon configuration.", "description_ar": "افحص إعدادات خدمة SSH الحالية."},
    {"command": "harden-ssh", "description": "Apply the approved SSH hardening baseline and validate its syntax.", "description_ar": "طبّق إعدادات SSH الآمنة المعتمدة وتحقق من صحتها."},
    {"command": "sshd -t -f /tmp/netops-lab/sshd_config", "description": "Validate SSH configuration without starting the daemon.", "description_ar": "تحقق من إعدادات SSH دون تشغيل الخدمة."},
    {"command": "reset-lab", "description": "Restore the disposable lab files to their initial state.", "description_ar": "أعد ملفات المختبر المؤقتة إلى حالتها الأولية."},
]

COMMAND_MAP = {
    "whoami": ["/usr/bin/whoami"],
    "uname -a": ["/usr/bin/uname", "-a"],
    "ip -brief address": ["/usr/sbin/ip", "-brief", "address"],
    "ss -tuln": ["/usr/bin/ss", "-tuln"],
    "ps -eo pid,comm,args": ["/usr/bin/ps", "-eo", "pid,comm,args"],
    "cat /tmp/netops-lab/auth.log": ["/usr/bin/cat", str(AUTH_LOG)],
    "grep -i 'failed password' /tmp/netops-lab/auth.log": [
        "/usr/bin/grep", "-i", "failed password", str(AUTH_LOG)
    ],
    "cat /tmp/netops-lab/sshd_config": ["/usr/bin/cat", str(SSH_CONFIG)],
    "sshd -t -f /tmp/netops-lab/sshd_config": [
        "/usr/sbin/sshd", "-t", "-f", str(SSH_CONFIG)
    ],
}


class CommandRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    command: str = Field(min_length=1, max_length=160)


def _ensure_host_key() -> None:
    if HOST_KEY.exists():
        return
    result = subprocess.run(
        ["/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(HOST_KEY)],
        capture_output=True,
        text=True,
        timeout=4,
        check=False,
        shell=False,
        close_fds=True,
        env={"PATH": "/usr/bin:/usr/sbin:/bin:/sbin", "LANG": "C"},
    )
    if result.returncode != 0:
        raise RuntimeError("Unable to create the disposable lab SSH host key.")


def _write_baseline() -> None:
    LAB_DIR.mkdir(parents=True, exist_ok=True)
    _ensure_host_key()
    AUTH_LOG.write_text(BASELINE_AUTH_LOG, encoding="utf-8")
    SSH_CONFIG.write_text(BASELINE_SSH_CONFIG, encoding="utf-8")


def _ensure_lab() -> None:
    if not AUTH_LOG.exists() or not SSH_CONFIG.exists():
        _write_baseline()


def _execute(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argv,
        cwd=str(LAB_DIR),
        capture_output=True,
        text=True,
        timeout=4,
        check=False,
        shell=False,
        close_fds=True,
        env={"PATH": "/usr/bin:/usr/sbin:/bin:/sbin", "LANG": "C"},
    )


@app.on_event("startup")
def initialize_lab() -> None:
    with _lock:
        _ensure_lab()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "isolated-linux-runner", "execution": "allowlist-only"}


@app.get("/commands")
def list_commands() -> list[dict]:
    return COMMANDS


@app.get("/state")
def lab_state() -> dict:
    """Return a small, sanitized, independently validated lab state."""
    with _lock:
        _ensure_lab()
        settings: dict[str, str] = {}
        for line in SSH_CONFIG.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2 and not parts[0].startswith("#"):
                settings[parts[0].lower()] = parts[1].strip().lower()
        try:
            validation = _execute(COMMAND_MAP["sshd -t -f /tmp/netops-lab/sshd_config"])
            config_valid = validation.returncode == 0
        except subprocess.TimeoutExpired:
            config_valid = False
        permit_root_login = settings.get("permitrootlogin", "default")
        password_authentication = settings.get("passwordauthentication", "default")
        hardened = (
            permit_root_login == "no"
            and password_authentication == "no"
            and settings.get("pubkeyauthentication") == "yes"
        )
        return {
            "permit_root_login": permit_root_login,
            "password_authentication": password_authentication,
            "public_key_authentication": settings.get("pubkeyauthentication", "default"),
            "config_valid": config_valid,
            "hardened": hardened and config_valid,
        }


@app.post("/command")
def run_command(request: CommandRequest) -> dict:
    command = request.command.strip()
    allowed = {item["command"] for item in COMMANDS}
    if command not in allowed:
        raise HTTPException(status_code=422, detail="Command is not in the approved lab allowlist.")

    with _lock:
        _ensure_lab()
        if command == "reset-lab":
            _write_baseline()
            return {
                "command": command,
                "stdout": "Lab files restored to the initial baseline.",
                "stderr": "",
                "exit_code": 0,
            }
        if command == "harden-ssh":
            SSH_CONFIG.write_text(HARDENED_SSH_CONFIG, encoding="utf-8")
            try:
                result = _execute(COMMAND_MAP["sshd -t -f /tmp/netops-lab/sshd_config"])
            except subprocess.TimeoutExpired:
                SSH_CONFIG.write_text(BASELINE_SSH_CONFIG, encoding="utf-8")
                raise HTTPException(status_code=504, detail="SSH configuration validation timed out.") from None
            if result.returncode != 0:
                SSH_CONFIG.write_text(BASELINE_SSH_CONFIG, encoding="utf-8")
                return {
                    "command": command,
                    "stdout": result.stdout[:12000],
                    "stderr": result.stderr[:12000],
                    "exit_code": result.returncode,
                }
            return {
                "command": command,
                "stdout": "SSH hardening baseline applied. sshd -t validated the configuration. The SSH daemon was not started or reloaded.",
                "stderr": result.stderr[:12000],
                "exit_code": 0,
            }

        try:
            result = _execute(COMMAND_MAP[command])
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=504, detail="Command exceeded the 4-second execution limit.") from None
        return {
            "command": command,
            "stdout": result.stdout[:12000],
            "stderr": result.stderr[:12000],
            "exit_code": result.returncode,
        }
