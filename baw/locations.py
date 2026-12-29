"""Where Steam emulators / cracks keep their achievement saves."""

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

# File names (lower case) that hold achievement progress.
SAVE_FILE_NAMES = {
    "achievements.json",
    "achievements.ini",
    "achiev.ini",
    "achieve.dat",
    "stats.ini",
    "user_stats.ini",
    "creamapi.achievements.cfg",
}


@dataclass(frozen=True)
class SaveRoot:
    """A folder containing one sub-folder per Steam AppID."""

    emulator: str
    path: Path
    # True when the folder contains wildcard user sub-folders before the AppID
    # (Reloaded / 3DM: %PROGRAMDATA%/Steam/<user>/<appid>/stats/achievements.ini).
    user_level: bool = False


def _env(name: str, fallback: Optional[str] = None) -> Optional[Path]:
    value = os.environ.get(name) or fallback
    return Path(value) if value else None


def documents_folder() -> Optional[Path]:
    """The real "My Documents" folder (may be redirected to OneDrive or another drive)."""
    if sys.platform == "win32":
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            )
            value, _ = winreg.QueryValueEx(key, "Personal")
            return Path(os.path.expandvars(value))
        except OSError:
            pass
    home = _env("USERPROFILE") or Path.home()
    return home / "Documents"


def default_roots() -> List[SaveRoot]:
    windows = sys.platform == "win32"
    roots = _windows_roots(
        _env("APPDATA"), _env("LOCALAPPDATA"), _env("PUBLIC", "C:\\Users\\Public" if windows else None),
        _env("PROGRAMDATA"), documents_folder(),
    )
    # Off Windows the variables above are usually unset; saves live in Proton/Wine prefixes.
    return roots if windows else roots + linux_roots()


def _windows_roots(appdata: Optional[Path], local: Optional[Path], public: Optional[Path],
                   programdata: Optional[Path], docs: Optional[Path]) -> List[SaveRoot]:
    roots: List[SaveRoot] = []

    def add(emulator: str, base: Optional[Path], *parts: str, user_level: bool = False) -> None:
        if base is not None:
            roots.append(SaveRoot(emulator, base.joinpath(*parts), user_level))

    add("Goldberg", appdata, "Goldberg SteamEmu Saves")
    add("GSE (gbe_fork)", appdata, "GSE Saves")
    add("CODEX", public, "Documents", "Steam", "CODEX")
    add("CODEX", appdata, "Steam", "CODEX")
    add("RUNE", public, "Documents", "Steam", "RUNE")
    add("RUNE", appdata, "Steam", "RUNE")
    add("EMPRESS", appdata, "EMPRESS")
    add("EMPRESS", public, "Documents", "EMPRESS")
    add("OnlineFix", public, "Documents", "OnlineFix")
    add("CreamAPI", appdata, "CreamAPI")
    add("SKIDROW", local, "SKIDROW")
    add("SKIDROW", docs, "SKIDROW")
    add("Reloaded / 3DM", programdata, "Steam", user_level=True)
    # CODEX-style emulators (steam_emu.ini) save to ...\Steam\<group name>\<AppID>; the
    # group name differs per release (CODEX, RUNE, PLAZA, ...), so take every one present.
    for base in (public / "Documents" if public else None, appdata, docs):
        steam = base / "Steam" if base is not None else None
        if steam is None or not steam.is_dir():
            continue
        add("Steam emulator", steam)
        try:
            groups = sorted(p for p in steam.iterdir() if p.is_dir() and not p.name.isdigit())
        except OSError:
            groups = []
        for group in groups:
            add(group.name, group)
    # De-duplicate while keeping order (e.g. when two env vars point at the same place).
    seen = set()
    unique = []
    for root in roots:
        key = str(root.path).lower()
        if key not in seen:
            seen.add(key)
            unique.append(root)
    return unique


def proton_prefixes(home: Path) -> List[Path]:
    """Wine prefixes of Steam's Proton games: native Steam, Flatpak Steam and the ~/.steam link."""
    steam_dirs = [
        home / ".local" / "share" / "Steam",
        home / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam",
        home / ".steam" / "steam",
    ]
    prefixes: List[Path] = []
    seen = set()
    for steam in steam_dirs:
        try:
            games = list((steam / "steamapps" / "compatdata").iterdir())
        except OSError:
            continue
        for game in games:
            pfx = game / "pfx"
            key = os.path.realpath(pfx)
            if pfx.is_dir() and key not in seen:
                seen.add(key)
                prefixes.append(pfx)
    return prefixes


def linux_roots(home: Optional[Path] = None) -> List[SaveRoot]:
    """Linux: native Goldberg saves, plus the Windows emulator folders inside each Proton/Wine prefix."""
    home = home or Path.home()
    roots = [SaveRoot("Goldberg", home / ".local" / "share" / "Goldberg SteamEmu Saves")]
    for prefix in proton_prefixes(home):
        drive_c = prefix / "drive_c"
        users = drive_c / "users"
        try:
            user_dirs = [u for u in users.iterdir() if u.is_dir() and u.name.lower() != "public"]
        except OSError:
            continue
        for user in user_dirs:
            roots += _windows_roots(
                user / "AppData" / "Roaming", user / "AppData" / "Local", users / "Public",
                drive_c / "ProgramData", user / "Documents",
            )
    return roots


COMMON_GAME_FOLDERS = (
    "Games",
    "GOG Games",
    r"Program Files (x86)\GOG Galaxy\Games",
    r"Program Files\GOG Galaxy\Games",
)


def fixed_drives() -> List[Path]:
    """Local hard drives only (skips card readers / DVD drives that can stall or prompt)."""
    if sys.platform != "win32":
        return []
    try:
        import ctypes

        mask = ctypes.windll.kernel32.GetLogicalDrives()
        drives = []
        for i in range(26):
            if mask >> i & 1:
                root = f"{chr(65 + i)}:\\"
                if ctypes.windll.kernel32.GetDriveTypeW(root) == 3:  # DRIVE_FIXED
                    drives.append(Path(root))
        return drives
    except Exception:
        return [Path("C:\\")]


def common_game_folders() -> List[Path]:
    found = []
    for drive in fixed_drives():
        for name in COMMON_GAME_FOLDERS:
            path = drive / name
            if path.is_dir():
                found.append(path)
    return found


def steam_install_dir() -> Optional[Path]:
    candidates: List[Path] = []
    if sys.platform == "win32":
        try:
            import winreg

            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
            value, _ = winreg.QueryValueEx(key, "SteamPath")
            candidates.append(Path(value))
        except OSError:
            pass
        candidates.append(Path(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")) / "Steam")
    else:
        candidates += [Path.home() / ".steam" / "steam", Path.home() / ".local" / "share" / "Steam"]
    for path in candidates:
        if path.is_dir():
            return path
    return None
