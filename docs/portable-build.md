# Building a portable patched Discord Phoenix (development)

`bypass.py` patches an existing installation in place. If you want a **single portable bundle with the expiry bypass already baked in**, apply the patch to [Vendicated/DiscordPhoenixPatcher](https://github.com/Vendicated/DiscordPhoenixPatcher) and build from the official distro archive — the output has all PhoenixPatcher patches **and** the build-expiry bypass applied before extraction/compression.

## 1. Apply the patch to DiscordPhoenixPatcher

```bash
cd ~/DiscordPhoenixPatcher          # or C:\Users\you\DiscordPhoenixPatcher
git apply /path/to/discorddeveloperpatcher/patches/discordphoenixpatcher-expiry-bypass.patch
```

The patch adds `src/native/buildExpiry.ts` and calls `patchBuildExpiry(bytes)` in `src/desktop/archive.ts` right after `patchPhoenixHost(...)`. It is enabled by default; pass `--no-bypass-expiry` to `patchDesktop.ts` to opt out. The helper works on the raw host bytes for **all platforms** (PE / ELF / Mach-O) before the archive is split into files.

## 2. Build a portable ZIP

```bash
# Windows (PowerShell)
node scripts/patchDesktop.ts --force --output .\DiscordPhoenix-Patched-Portable-win-x64.zip

# Linux / macOS
pnpm patch-desktop --force --output ./DiscordPhoenix-Patched-Portable.zip
```

The CLI downloads and SHA-256-verifies the latest `full.distro`, patches the host executable(s), and writes a self-contained ZIP (or, without `--output`, an extracted directory). Copy the ZIP or folder to any PC and run `DiscordDevelopment.exe` / `bin/DiscordDevelopment` / the `.app` bundle directly — no patcher or `bypass.py` needed.

To build offline from an already downloaded `full.distro`:

```bash
node scripts/patchDesktop.ts --input path/to/full.distro --sha256 <hash> --force --output patched.zip
```

## 3. Verify the bundle

```bash
python3 bypass.py path/to/extracted-folder --status --no-kill --no-restart
```

Expected: `commit_time` around 10 years in the future (default `2030-01-01T00:00:00Z`), strategy `release-blob`. On launch, `%LOCALAPPDATA%\DiscordPhoenix\logs\discord-desktop.log` (or the platform equivalent) should show `gateway: connection ... "state":"Connected"` and no `libdiscord::build_expiry` warnings.

## Notes

- **Settings are not inside the bundle by default.** Phoenix stores user data in `%LOCALAPPDATA%\DiscordPhoenix` (Windows), `~/.config/DiscordPhoenix` (Linux) or `~/Library/Application Support/DiscordPhoenix` (macOS). For a fully self-contained profile, launch with `DISCORD_USER_DATA_DIR` pointing to a `user-data` folder next to the executable (this creates a fresh, logged-out profile).
- Re-run step 2 whenever Discord ships a new development build; the expiration bypass is baked into each new build automatically.
- Modified clients invalidate Discord's code signature and may be subject to integrity checks / ToS restrictions.
