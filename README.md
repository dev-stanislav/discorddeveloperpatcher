# discorddeveloperpatcher

Universal, dependency-free bypass (`phoenix-expiry-bypass`) for the **"Build expired — This build has expired. Please update to the latest version."** screen in patched **Discord Phoenix (development)** clients on **Windows, Linux and macOS**.

## Why this works

Phoenix development builds are time-bombed client-side: `libdiscord::build_stamp` derives the build time from the ASCII decimal `commit_time` embedded in the host executable, and `libdiscord::build_expiry` disconnects the gateway **14 days** later.

That `commit_time` is stored as 10 plain ASCII digits (e.g. `1797012615` = `2026-12-11T18:10:15Z`). Rewriting those 10 bytes with a later Unix timestamp:

- keeps the executable size and layout identical (no code patched, no relocations);
- works on PE (`.exe`), ELF and Mach-O binaries;
- survives any upstream patcher output as long as the release metadata format stays similar.

The tool auto-detects the stamp using the embedded `release_version` blob and a Sentry-style release string as a fallback, so it works across build versions without hardcoded offsets.

> [!WARNING]
> This modifies a third-party client and invalidates its code signature. It may violate Discord's ToS or trigger client integrity checks. Use at your own risk, and keep the `.bak` backup.

## Quick start

No installation needed — Python 3.9+ standard library only:

```bash
# Windows (PowerShell)
python bypass.py

# Linux / macOS
python3 bypass.py
```

Run it **inside** your patched `discord-phoenix-*` folder, or point it at any folder/executable:

```bash
python bypass.py "C:\Users\you\DiscordPhoenixPatcher\discord-phoenix-2.0.101497-win-x64"
python bypass.py ./DiscordDevelopment.exe
python bypass.py ~/DiscordPhoenixPatcher --dry-run
```

By default it sets the build stamp ~10 years into the future, creates `<exe>.bak`, closes the running client, patches the 10 bytes and relaunches it.

### Install as a CLI

```bash
pip install .
phoenix-expiry-bypass --status
```

## Supported layouts

Executable discovery follows `Vendicated/DiscordPhoenixPatcher` (`src/desktop/archive.ts`):

| Platform | Paths searched |
| --- | --- |
| Windows | `DiscordDevelopment.exe`, `Discord.exe` |
| Linux | `bin/DiscordDevelopment`, `bin/discord-phoenix` |
| macOS | `Discord Development.app/Contents/MacOS/Discord Development`, `Discord Phoenix.app/Contents/MacOS/Discord` |

## CLI options

```
usage: phoenix-expiry-bypass [-h] [--timestamp TIMESTAMP] [--years YEARS]
                             [--offset OFFSET] [--dry-run] [--status]
                             [--restore] [--no-backup] [--no-kill]
                             [--no-restart] [--version]
                             [path ...]
```

| Flag | Description |
| --- | --- |
| `path ...` | Executable(s) or directory(ies) to scan recursively (default: `.`) |
| `--timestamp` | Replacement 10-digit Unix timestamp (default: ~10 years ahead) |
| `--years` | How many years ahead when `--timestamp` is omitted (default: `10`) |
| `--offset` | Manual decimal byte offset of the 10-digit stamp, if auto-detection fails |
| `--dry-run` | Print the detected stamp and intended change without writing |
| `--status` | Only show detected stamps |
| `--restore` | Restore original executable from `<exe>.bak` |
| `--no-backup` | Skip creating `.bak` |
| `--no-kill` / `--no-restart` | Don't close / relaunch the client |

Example output:

```
[*] C:\Users\you\DiscordPhoenixPatcher\discord-phoenix-2.0.101497-win-x64\DiscordDevelopment.exe (PE, win)
    commit_time: 1797012615 (2026-12-11T18:10:15Z)  [offset 0x130d4f2, release-blob]
    backup: ...\DiscordDevelopment.exe.bak
    patched -> 1893456000 (2030-01-01T00:00:00Z)
    client restarted
```

## Portable build with the patch baked in

A prebuilt **patched portable ZIP for Windows x64** is available in [Releases](https://github.com/dev-stanislav/discorddeveloperpatcher/releases/latest) — unzip and launch `DiscordDevelopment.exe`, no extra steps.

Want to build it yourself for any platform (no need to run `bypass.py` after every update)? Apply [`patches/discordphoenixpatcher-expiry-bypass.patch`](patches/discordphoenixpatcher-expiry-bypass.patch) to `Vendicated/DiscordPhoenixPatcher` and build with `patchDesktop.ts --force --output patched.zip`. See [docs/portable-build.md](docs/portable-build.md) for the full Windows/Linux/macOS instructions.

## Typical workflow with DiscordPhoenixPatcher

After every `patchDesktop.ts --force` (which replaces the executable with a fresh expired-soon build), re-apply the bypass:

**Windows (PowerShell)**

```powershell
cd C:\Users\you\DiscordPhoenixPatcher
node scripts/patchDesktop.ts --force
.\scripts\patch-desktop-hook.ps1
```

**Linux / macOS**

```bash
cd ~/DiscordPhoenixPatcher
pnpm patch-desktop --force
./scripts/patch-desktop-hook.sh
```

The hook scripts simply run `patch-desktop` and then this bypass on the resulting directory.

## Verification

After patching, check `%LOCALAPPDATA%\DiscordPhoenix\logs\discord-desktop.log` (Windows) or the platform equivalent:

- `gateway: connection ... "state":"Connected"` — good;
- no new `libdiscord::build_expiry` / `build expired: disconnecting` warnings.

## Development

```bash
python -m unittest discover -s tests -t . -v
```

CI runs the test suite on Windows, Linux and macOS across Python 3.9–3.13. Set `PHOENIX_EXE=/path/to/DiscordDevelopment.exe` to additionally run a detection test against a real binary.

## Коротко українською / по-русски

Пропатчений Discord Phoenix Development сам відключає білд через **14 днів** від `commit_time`, який зашитий у `DiscordDevelopment.exe` звичайними 10 ASCII-цифрами. Скрипт знаходить цей час у бінарнику (Windows / Linux / macOS), робить `.bak`, замінює лише 10 байт на дату ~на 10 років уперед і перезапускає клієнт.

```powershell
python bypass.py "C:\Users\you\DiscordPhoenixPatcher"
```

Після повторного запуску `patchDesktop.ts --force` байпас треба застосувати знову (або використати `scripts/patch-desktop-hook.ps1`). Відкат: `python bypass.py --restore`.

## License

MIT — see [LICENSE](LICENSE).
