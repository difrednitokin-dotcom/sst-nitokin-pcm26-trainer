"""Read-only discovery of PCM 26 save folders (no game process required)."""
import os
from pathlib import Path

GAME = 'Pro Cycling Manager 2026'
FOLDERS = ('Cloud', 'Saves', 'Users', 'WeeklySaves')
MAX_DIRS = 2000
MAX_FILES = 500
MAX_DEPTH = 8

def roots():
    home = Path.home()
    result = []
    for var in ('APPDATA', 'LOCALAPPDATA'):
        if os.environ.get(var):
            result.append(Path(os.environ[var]) / GAME)
    result.extend((home/'AppData'/'Roaming'/GAME, home/'AppData'/'Local'/GAME,
                   home/'Documents'/GAME))
    return result

def discover(game_roots=None):
    files = {}
    seen_dirs = set()
    truncated = False
    for root in (roots() if game_roots is None else game_roots):
        root = Path(root)
        for folder in FOLDERS:
            start = root / folder
            if not start.is_dir():
                continue
            for current, dirs, names in os.walk(start, followlinks=False):
                p = Path(current)
                try:
                    key = os.path.normcase(str(p.resolve()))
                except (OSError, RuntimeError):
                    dirs[:] = []
                    continue
                if key in seen_dirs:
                    dirs[:] = []
                    continue
                if len(seen_dirs) >= MAX_DIRS:
                    truncated = True
                    dirs[:] = []
                    break
                seen_dirs.add(key)
                if len(p.relative_to(start).parts) >= MAX_DEPTH:
                    truncated |= bool(dirs)
                    dirs[:] = []
                else:
                    dirs[:] = sorted(d for d in dirs if not (p/d).is_symlink())
                for name in names:
                    if not name.lower().endswith('.cdb'):
                        continue
                    f = p / name
                    try:
                        if not f.is_file() or f.is_symlink():
                            continue
                        st = f.stat()
                        if st.st_size == 0:
                            continue
                        key = os.path.normcase(str(f.resolve()))
                        files[key] = dict(name=f.name, path=str(f), dir=False,
                                          folder=str(p), modified=st.st_mtime, sizeBytes=st.st_size)
                    except (OSError, RuntimeError):
                        continue
    items = sorted(files.values(), key=lambda x: (-x['modified'], x['path'].casefold()))
    return items[:MAX_FILES], truncated or len(items)>MAX_FILES
