# Code layout

What each module in `baw/` does. Rows marked *(open PR)* describe modules that are not on `main` yet.

| Module | Job |
| --- | --- |
| `baw/__main__.py` | CLI: `gui` (default), `--background`, `scan`, `doctor`, `test-popup`, `--offline` |
| `baw/app.py` | Tk main window (right-click a game to hide it; `Config.hidden_games`), Settings dialog, worker thread, popup pipeline, single instance (localhost:47863) |
| `baw/config.py` | `Config` dataclass ↔ `%APPDATA%\BetterAchievementWatcher\config.json` (`BAW_DATA_DIR` overrides it, used by tests; `~/.config/better-achievement-watcher` off Windows) |
| `baw/locations.py` | Emulator save roots (Goldberg, GSE, every `...\Steam\<group>` folder, EMPRESS, OnlineFix, CreamAPI, SKIDROW, Reloaded/3DM), common game folders on fixed drives, Steam install dir. Linux roots (native Goldberg, Proton/Wine prefixes): *(open PR #39)* |
| `baw/scanner.py` | Finds save files: AppID subfolders under the roots; in game folders, `steam_api(64).dll` → AppID detection (steam_appid.txt, ini `AppId=`, Unreal layouts), local saves, `local_save_path` / ini `Save*=` paths, Xbox `Achievements.json` |
| `baw/parsers.py` | Generic save parser: JSON (Goldberg/GSE/EMPRESS, Xbox `progressState`), INI per-achievement sections, flat sections, 3DM/RLD hex little-endian values, UTF-16. Returns `None` for "not readable yet" and `{}` for "read, no achievements" |
| `baw/steam_local.py` | Owned Steam games from `Steam\appcache\stats\UserGameStats_<account>_<appid>.bin`. Viewer only: never pops up. Only installed (`appmanifest_*.acf` in any library) or played games are listed |
| `baw/native.py` | Games that store achievements in their own save format instead of through an emulator (ReStory: gzip'd JSON in `LocalLow\Mandragora`). One table entry per game |
| `baw/epic.py` | Nemirtingas Epic emulator saves under `%APPDATA%\NemirtingasEpicEmu` (achievements.json + achievements_db.json); stable id from the folder. Untested with a real game |
| `baw/galaxy_db.py` *(open PR #36)* | Games played through the real GOG Galaxy client: reads `Galaxy\Applications\<clientId>\Gameplay\<user>\gameplay.db` (SQLite copy, names from `galaxy-2.0.db`). Viewer only. Not yet checked against a real Galaxy install |
| `baw/universelan.py` *(open PR #37)* | GOG games run through UniverseLAN: `%LOCALAPPDATA%\UniverseLAN\<gogId>\UniverseLANData\Achievements.ini`. Names are the keys; id derived from the GOG id. Not yet checked against a real install |
| `baw/xbox.py` | 1911 Xbox emulator `Achievements.json`: title id as the game id, schema read from the file itself |
| `baw/schema.py` | Achievement names/icons/rarity. Order: keyless `IPlayerService/GetGameAchievements` → Web API (optional key) → `steam_settings/achievements.json` → Steam's `UserGameStatsSchema_*.bin`. Binary KeyValues parser, disk cache, icon cache, `borrowed_by` detection |
| `baw/watcher.py` | Polls file signatures (mtime, size), merges states per game, reports new unlocks (silent on startup, quiet for owned Steam games) |
| `baw/notify.py` | Popup window (non-activating, click-through, DPI aware), Steam sound or generated chime. Windows only |
| `baw/gog.py` | GOG games: find them (`goggame-*.info` + Galaxy SDK), achievement keys matched to the Steam twin, save files in `<data>/gog/<gameId>/` (Goldberg format) |
| `baw/galaxy_service.py` | Local stand-in for GOG Galaxy's communication service on 127.0.0.1:9977: offline sign-in, stats/achievement lists, records unlocks. See `research/gog/README.md` |
| `baw/galaxy_hook.py` | Opt-in fix for games whose GOG SDK refuses online-only calls offline (IRON NEST): attaches as a debugger and no-ops the SDK's "not logged on" guard. See `research/gog/PEER_FINDINGS.md` |
| `baw/gog_setup.py` | One-time GOG setup: GalaxyPeer download (SHA-256 checked), Comet's dummy `GalaxyCommunication` service (pinned hash, one UAC prompt) |
| `baw/update.py` | GitHub latest-release check, version compare, exe download |
| `baw/install.py` | Self-install to `%LOCALAPPDATA%\Programs\Better Achievement Watcher` + Start menu shortcut; quits a running copy via the instance port |
| `baw/startup.py` | "Start with Windows" via the HKCU Run key |
