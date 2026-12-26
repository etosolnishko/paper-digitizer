"""Compatibility launcher. Installation itself uses a private interpreter."""
import os
import subprocess
import sys
root = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
if os.name == "nt":
    cmd = ["powershell.exe", "-NoProfile", "-File", os.path.join(root,"install.ps1")]
    args = ["-Upgrade" if a == "--upgrade" else a for a in args]
else:
    cmd = ["/bin/sh", os.path.join(root,"install.sh")]
sys.exit(subprocess.call(cmd + args))
