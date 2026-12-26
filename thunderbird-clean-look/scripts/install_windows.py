#!/usr/bin/env python3
"""Install the Thunderbird clean look on Windows.

Waits for Thunderbird to quit on its own, creates a SHA-256-verified backup of
look files and .msf folder indexes, installs user.js and chrome/userChrome.css,
applies and verifies message-list columns over Marionette, restores the backup
if a step fails, and relaunches Thunderbird normally.

Never force-closes Thunderbird. Stdlib only.

Examples:
  python install_windows.py --dry-run
  python install_windows.py --timeout 600
  python install_windows.py --profile default-release --backup-dir D:\\tb-backup
"""

from __future__ import annotations

import argparse
import configparser
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
LOOK_DIR = SCRIPT_DIR.parent
SOURCE_USER_JS = LOOK_DIR / "user.js"
SOURCE_USER_CHROME = LOOK_DIR / "chrome" / "userChrome.css"
APPLY_COLUMNS = SCRIPT_DIR / "apply_columns.py"

DEFAULT_TIMEOUT = 600
MARIONETTE_PORT = 2828
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_FLAGS = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP

LOOK_FILES = (
    ("user.js", Path("user.js")),
    ("chrome/userChrome.css", Path("chrome") / "userChrome.css"),
    ("xulstore.json", Path("xulstore.json")),
)


def say(*parts: object) -> None:
    print(time.strftime("%H:%M:%S"), *parts, flush=True)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def thunderbird_root() -> Path:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise RuntimeError("APPDATA is not set; cannot locate Thunderbird profiles.")
    return Path(appdata) / "Thunderbird"


def parse_ini(path: Path) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str  # keep Thunderbird key casing
    if path.is_file():
        parser.read(path, encoding="utf-8")
    return parser


def resolve_profile_path(raw: str, root: Path) -> Path:
    candidate = Path(raw)
    if candidate.is_absolute():
        return candidate
    return (root / raw).resolve()


def profiles_from_ini(root: Path) -> list[tuple[str, Path, bool]]:
    """Return (name, path, is_default) entries from profiles.ini / installs.ini."""
    found: list[tuple[str, Path, bool]] = []
    profiles_ini = parse_ini(root / "profiles.ini")
    installs_ini = parse_ini(root / "installs.ini")

    install_defaults: set[Path] = set()
    for section in list(installs_ini.sections()) + list(profiles_ini.sections()):
        if not section.lower().startswith("install"):
            continue
        default = installs_ini.get(section, "Default", fallback="") or profiles_ini.get(
            section, "Default", fallback=""
        )
        if default:
            install_defaults.add(resolve_profile_path(default, root))

    for section in profiles_ini.sections():
        if not section.lower().startswith("profile"):
            continue
        raw_path = profiles_ini.get(section, "Path", fallback="")
        if not raw_path:
            continue
        is_relative = profiles_ini.get(section, "IsRelative", fallback="1") == "1"
        path = (root / raw_path).resolve() if is_relative else Path(raw_path)
        name = profiles_ini.get(section, "Name", fallback=path.name)
        marked_default = profiles_ini.get(section, "Default", fallback="0") == "1"
        found.append((name, path, marked_default or path in install_defaults))
    return found


def default_release_dirs(root: Path) -> list[Path]:
    profiles_dir = root / "Profiles"
    if not profiles_dir.is_dir():
        return []
    return sorted(
        path
        for path in profiles_dir.iterdir()
        if path.is_dir() and path.name.endswith(".default-release")
    )


def detect_profile(explicit: str | None) -> Path:
    root = thunderbird_root()
    profiles_dir = root / "Profiles"

    if explicit:
        given = Path(explicit).expanduser()
        candidates = []
        if given.is_absolute():
            candidates.append(given)
        else:
            candidates.extend(
                [
                    Path.cwd() / given,
                    profiles_dir / given,
                    root / given,
                ]
            )
            for name, path, _default in profiles_from_ini(root):
                if name == explicit or path.name == explicit:
                    candidates.append(path)
        for candidate in candidates:
            if candidate.is_dir():
                return candidate.resolve()
        raise RuntimeError(f"Profile not found: {explicit}")

    ini_profiles = profiles_from_ini(root)
    defaults = [path for _name, path, is_default in ini_profiles if is_default and path.is_dir()]
    unique_defaults = list(dict.fromkeys(defaults))
    if len(unique_defaults) == 1:
        return unique_defaults[0]
    if len(unique_defaults) > 1:
        listed = ", ".join(str(path) for path in unique_defaults)
        raise RuntimeError(
            "More than one default Thunderbird profile was found. "
            f"Pass --profile with one of: {listed}"
        )

    release_dirs = default_release_dirs(root)
    if len(release_dirs) == 1:
        return release_dirs[0].resolve()
    if len(release_dirs) > 1:
        listed = ", ".join(path.name for path in release_dirs)
        raise RuntimeError(
            "More than one *.default-release profile was found under "
            f"{profiles_dir}. Pass --profile with one of: {listed}"
        )

    existing = [path for _name, path, _default in ini_profiles if path.is_dir()]
    if len(existing) == 1:
        return existing[0]
    if existing:
        listed = ", ".join(path.name for path in existing)
        raise RuntimeError(
            "Could not choose a Thunderbird profile automatically. "
            f"Pass --profile with one of: {listed}"
        )
    raise RuntimeError(
        f"No Thunderbird profile was found under {root}. Pass --profile with the profile folder."
    )


def standard_thunderbird_paths() -> list[Path]:
    paths: list[Path] = []
    for env_name in ("ProgramFiles", "ProgramFiles(x86)", "PROGRAMFILES", "PROGRAMFILES(X86)"):
        base = os.environ.get(env_name)
        if base:
            paths.append(Path(base) / "Thunderbird" / "thunderbird.exe")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        paths.append(Path(local) / "Thunderbird" / "thunderbird.exe")
        paths.append(Path(local) / "Mozilla Thunderbird" / "thunderbird.exe")
    which = shutil.which("thunderbird")
    if which:
        paths.append(Path(which))
    # Keep order, drop duplicates.
    unique: list[Path] = []
    seen: set[str] = set()
    for path in paths:
        key = str(path).lower()
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def detect_thunderbird(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit).expanduser()
        if path.is_dir():
            path = path / "thunderbird.exe"
        if path.is_file():
            return path.resolve()
        raise RuntimeError(f"Thunderbird executable not found: {explicit}")
    for path in standard_thunderbird_paths():
        if path.is_file():
            return path.resolve()
    searched = ", ".join(str(path) for path in standard_thunderbird_paths()) or "(none)"
    raise RuntimeError(
        "Thunderbird executable not found in the standard install locations. "
        f"Pass --thunderbird. Searched: {searched}"
    )


def default_backup_dir() -> Path:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return thunderbird_root() / "CleanLookBackups" / stamp


def thunderbird_running() -> bool:
    result = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq thunderbird.exe"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return "thunderbird.exe" in (result.stdout or "").lower()


def wait_until_quit(seconds: int, steady: int = 3) -> bool:
    deadline = time.time() + seconds
    quiet = 0
    while time.time() < deadline:
        quiet = 0 if thunderbird_running() else quiet + 1
        if quiet >= steady:
            return True
        time.sleep(2)
    return False


def marionette_open(port: int = MARIONETTE_PORT) -> bool:
    sock = socket.socket()
    sock.settimeout(1)
    try:
        sock.connect(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def launch_thunderbird(exe: Path, profile: Path, marionette: bool) -> bool:
    command = [str(exe), "-profile", str(profile)]
    env = os.environ.copy()
    if marionette:
        command.append("--marionette")
        env["MOZ_REMOTE_ALLOW_SYSTEM_ACCESS"] = "1"
    kwargs: dict[str, object] = {
        "env": env,
        "close_fds": True,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = CREATE_FLAGS
    subprocess.Popen(command, **kwargs)  # type: ignore[arg-type]
    if not marionette:
        time.sleep(5)
        return thunderbird_running()
    for _ in range(60):
        time.sleep(2)
        if marionette_open():
            time.sleep(20)
            return True
    return False


def run_columns(mode: str, port: int, widths: str | None) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, str(APPLY_COLUMNS), mode, "--port", str(port)]
    if widths and mode == "apply":
        command.extend(["--widths", widths])
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    say(mode, "rc", result.returncode)
    if result.stdout:
        print(result.stdout[-9000:], end="" if result.stdout.endswith("\n") else "\n", flush=True)
    if result.stderr and mode != "quit":
        print(result.stderr[-1500:], end="" if result.stderr.endswith("\n") else "\n", flush=True)
    return result


def copy_verified(src: Path, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return sha256_file(src) == sha256_file(dest)


def collect_msf_files(profile: Path) -> list[Path]:
    files: list[Path] = []
    for dirpath, _dirnames, filenames in os.walk(profile):
        for name in filenames:
            if name.lower().endswith(".msf"):
                files.append(Path(dirpath) / name)
    return files


def backup_profile(profile: Path, backup_dir: Path) -> tuple[int, int, dict[str, object]]:
    backup_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, object] = {
        "profile": str(profile),
        "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "files": [],
        "absent": [],
    }
    copied = 0
    mismatches = 0

    for _label, relative in LOOK_FILES:
        src = profile / relative
        if src.is_file():
            dest = backup_dir / relative
            ok = copy_verified(src, dest)
            mismatches += 0 if ok else 1
            copied += 1
            manifest["files"].append(
                {"path": relative.as_posix(), "sha256": sha256_file(src), "verified": ok}
            )
        else:
            manifest["absent"].append(relative.as_posix())

    for src in collect_msf_files(profile):
        relative = src.relative_to(profile)
        dest = backup_dir / relative
        ok = copy_verified(src, dest)
        mismatches += 0 if ok else 1
        copied += 1
        manifest["files"].append(
            {"path": relative.as_posix(), "sha256": sha256_file(src), "verified": ok}
        )

    (backup_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return copied, mismatches, manifest


def restore_backup(profile: Path, backup_dir: Path, why: str) -> None:
    say("RESTORE from backup:", why)
    manifest_path = backup_dir / "manifest.json"
    absent: list[str] = []
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            absent = list(manifest.get("absent") or [])
        except json.JSONDecodeError:
            absent = []

    for relative in absent:
        target = profile / Path(relative)
        if target.is_file():
            target.unlink()
            say("removed installed file that was absent before:", relative)

    if not backup_dir.is_dir():
        say("backup folder missing; restore skipped")
        return

    restored = 0
    mismatches = 0
    for dirpath, _dirnames, filenames in os.walk(backup_dir):
        for name in filenames:
            if name == "manifest.json":
                continue
            src = Path(dirpath) / name
            relative = src.relative_to(backup_dir)
            dest = profile / relative
            ok = copy_verified(src, dest)
            mismatches += 0 if ok else 1
            restored += 1
    say("restored files", restored, "mismatch", mismatches)


def install_look_files(profile: Path) -> None:
    chrome_dir = profile / "chrome"
    chrome_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE_USER_JS, profile / "user.js")
    shutil.copy2(SOURCE_USER_CHROME, chrome_dir / "userChrome.css")
    say(
        "installed",
        sha256_file(profile / "user.js")[:12],
        sha256_file(chrome_dir / "userChrome.css")[:12],
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Install the Thunderbird clean look on Windows. Waits for Thunderbird "
            "to quit, backs up look files and .msf indexes with SHA-256 checks, "
            "installs user.js and userChrome.css, applies and verifies columns, "
            "restores on failure, and relaunches Thunderbird. Never force-closes "
            "Thunderbird."
        )
    )
    parser.add_argument(
        "--profile",
        help=(
            "Thunderbird profile folder, folder name, or profiles.ini name. "
            "When omitted, the default-release profile is used if that choice is unambiguous."
        ),
    )
    parser.add_argument(
        "--thunderbird",
        help=(
            "Path to thunderbird.exe or its install folder. Defaults to the "
            "standard Windows install locations."
        ),
    )
    parser.add_argument(
        "--backup-dir",
        help=(
            "Folder for the verified backup. Defaults to "
            "%%APPDATA%%\\Thunderbird\\CleanLookBackups\\<timestamp>."
        ),
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"Seconds to wait for Thunderbird to quit (default: {DEFAULT_TIMEOUT}).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=MARIONETTE_PORT,
        help=f"Marionette port (default: {MARIONETTE_PORT}).",
    )
    parser.add_argument(
        "--widths",
        help="Optional column widths passed through to apply_columns.py apply.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the resolved profile, executable, backup folder, and planned steps without changing anything.",
    )
    return parser.parse_args(argv)


def planned_steps(profile: Path, exe: Path, backup_dir: Path, timeout: int) -> list[str]:
    return [
        f"Wait up to {timeout}s for Thunderbird to quit (no force-close).",
        f"Back up look files and .msf indexes from {profile} to {backup_dir}.",
        "Verify every backup copy with SHA-256.",
        f"Install {SOURCE_USER_JS.name} and chrome/{SOURCE_USER_CHROME.name} into {profile}.",
        f"Launch {exe} with --marionette, then run apply_columns.py apply and quit.",
        "Relaunch with --marionette, then run apply_columns.py verify and quit.",
        "On apply or verify failure, restore the backup.",
        f"Relaunch {exe} normally.",
    ]


def dry_run(args: argparse.Namespace) -> int:
    missing = [str(path) for path in (SOURCE_USER_JS, SOURCE_USER_CHROME, APPLY_COLUMNS) if not path.is_file()]
    if missing:
        say("missing source files:", ", ".join(missing))
        return 2
    try:
        profile = detect_profile(args.profile)
        exe = detect_thunderbird(args.thunderbird)
        backup_dir = Path(args.backup_dir).expanduser() if args.backup_dir else default_backup_dir()
    except RuntimeError as exc:
        say("dry-run could not resolve paths:", exc)
        return 2
    say("dry-run: no files will be changed")
    say("profile", profile)
    say("thunderbird", exe)
    say("backup-dir", backup_dir)
    say("timeout", args.timeout)
    say("thunderbird running", thunderbird_running() if sys.platform == "win32" else "unknown (not Windows)")
    for index, step in enumerate(planned_steps(profile, exe, backup_dir, args.timeout), start=1):
        say(f"{index}. {step}")
    return 0


def install(args: argparse.Namespace) -> int:
    if sys.platform != "win32":
        say("install_windows.py can change a profile only on Windows. Use --dry-run or --help here.")
        return 2

    for path in (SOURCE_USER_JS, SOURCE_USER_CHROME, APPLY_COLUMNS):
        if not path.is_file():
            say("missing source file:", path)
            return 2

    try:
        profile = detect_profile(args.profile)
        exe = detect_thunderbird(args.thunderbird)
    except RuntimeError as exc:
        say(str(exc))
        return 2

    backup_dir = Path(args.backup_dir).expanduser() if args.backup_dir else default_backup_dir()
    say("profile", profile)
    say("thunderbird", exe)
    say("backup-dir", backup_dir)

    say("waiting for Thunderbird to close")
    say("if the window is closed but thunderbird.exe is still listed, quit from the tray icon or File > Exit")
    if not wait_until_quit(args.timeout):
        say("TIMEOUT still running, nothing changed")
        return 3
    say("closed")

    copied, mismatches, _manifest = backup_profile(profile, backup_dir)
    say("backup files", copied, "mismatch", mismatches)
    if mismatches or thunderbird_running():
        say("STOP before changes; running:", thunderbird_running())
        return 4

    install_look_files(profile)

    def fail_and_restore(code: int, why: str, relaunch: bool) -> int:
        restore_backup(profile, backup_dir, why)
        if relaunch:
            launch_thunderbird(exe, profile, marionette=False)
        return code

    if not launch_thunderbird(exe, profile, marionette=True):
        say("STOP no control port; Thunderbird left open")
        return fail_and_restore(5, "Marionette port did not open after install", relaunch=False)

    applied = run_columns("apply", args.port, args.widths)
    run_columns("quit", args.port, None)
    if not wait_until_quit(90):
        say("STOP did not quit")
        return 6
    if applied.returncode:
        return fail_and_restore(7, "apply failed", relaunch=True)

    if not launch_thunderbird(exe, profile, marionette=True):
        say("STOP no control port on recheck")
        return fail_and_restore(8, "Marionette port did not open for verify", relaunch=False)

    verified = run_columns("verify", args.port, None)
    run_columns("quit", args.port, None)
    if not wait_until_quit(90):
        say("STOP did not quit after verify")
        return 9
    if verified.returncode:
        return fail_and_restore(10, "verify failed", relaunch=True)

    launch_thunderbird(exe, profile, marionette=False)
    time.sleep(10)
    say("opened normally; running", thunderbird_running(), "port open", marionette_open(args.port))
    say("DONE verify rc", verified.returncode)
    say("backup kept at", backup_dir)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.timeout < 1:
        say("--timeout must be at least 1 second")
        return 2
    if args.dry_run:
        if sys.platform != "win32":
            say("dry-run on this OS can only check source files; profile auto-detect needs Windows APPDATA.")
            missing = [
                str(path)
                for path in (SOURCE_USER_JS, SOURCE_USER_CHROME, APPLY_COLUMNS)
                if not path.is_file()
            ]
            if missing:
                say("missing source files:", ", ".join(missing))
                return 2
            say("source files present")
            say("planned installer: wait for quit, SHA-256 backup, install look files, apply, verify, restore on failure, relaunch")
            return 0
        return dry_run(args)
    return install(args)


if __name__ == "__main__":
    sys.exit(main())
