import os
import re

OLLAMA_MODEL   = os.getenv("OLLAMA_MODEL", "qwen2.5")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "120"))


def _resolve_ollama_base_url() -> str:
    if os.getenv("OLLAMA_BASE_URL"):
        return os.getenv("OLLAMA_BASE_URL")

    # Detect WSL by checking /proc/version for "microsoft"
    try:
        with open("/proc/version") as f:
            if "microsoft" in f.read().lower():
                # Reach the Windows host via the nameserver in /etc/resolv.conf
                with open("/etc/resolv.conf") as rc:
                    for line in rc:
                        m = re.match(r"nameserver\s+(\S+)", line)
                        if m:
                            return f"http://{m.group(1)}:11434"
    except OSError:
        pass

    return "http://localhost:11434"


OLLAMA_BASE_URL = _resolve_ollama_base_url()
