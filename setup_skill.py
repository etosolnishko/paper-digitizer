"""Install the beta in one personal skill directory, without replacing existing files."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

def install():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=["codex", "claude"])
    parser.add_argument("--upgrade", action="store_true")
    args = parser.parse_args()
    print("Using Python",sys.version.split()[0],sys.executable,flush=True)
    root = Path(__file__).resolve().parent
    home = Path.home()
    base = home / (".agents" if args.host == "codex" else ".claude")
    dest = base / "skills" / "paper-digitizer"
    backup = None
    if dest.is_symlink() or (dest.exists() and not args.upgrade):
        raise SystemExit(f"Already present at {dest}. Move the previous copy outside skills before installing.")
    if args.host == 'codex' and (home/'.codex/skills/paper-digitizer').exists():
        raise SystemExit("An older skill is in ~/.codex/skills/paper-digitizer. Move it outside skills first.")
    if dest.exists():
        import uuid
        if not (dest/"VERSION").is_file() or not (dest/"SKILL.md").is_file() or root == dest or dest in root.parents:
            raise SystemExit("Upgrade from a separate extracted release and check your existing skill.")
        backup = base / "paper-digitizer-backups" / uuid.uuid4().hex
        backup.parent.mkdir(exist_ok=True)
        dest.rename(backup)
        print("Previous version saved at",backup)
    created=False
    try:
        dest.mkdir(parents=True)
        created=True
        env = dest / ".venv"
        venv.EnvBuilder(with_pip=True, symlinks=os.name != "nt").create(env)
        py = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        subprocess.run([py, "-m", "pip", "install", "--disable-pip-version-check", "-r", root/"requirements.txt"], check=True)
        subprocess.run([py, "-m", "pip", "check"], check=True)
        shutil.copytree(root/"examples", dest/"examples")
        shutil.copytree(root/"scripts", dest/"scripts", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for name in ["README.md","GUIDE.md","example.json","bars.json","requirements.txt","VERSION"]:
            shutil.copy2(root/name, dest/name)
        subprocess.run([py, "-m", "unittest", "discover", "-s", "scripts"], cwd=dest, check=True)
        shutil.copy2(root/"SKILL.md", dest/"SKILL.md")
    except BaseException:
        if created: shutil.rmtree(dest, ignore_errors=True)
        if backup: backup.rename(dest)
        raise
    print(f"Installed at {dest}. Open a new session in {args.host}.")
if __name__ == "__main__":
    install()
