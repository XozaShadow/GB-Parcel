# Thunderbird clean look

A reusable Thunderbird layout from **Parcel · Mail Bot**: calm dark colours, Table View with single-line rows, short `MM/dd` dates, and a consistent message-list column order.

The stylesheet is **dark-only**. A light theme stays stock. Message bodies are not restyled.

## Features

- Enables profile stylesheets and applies `chrome/userChrome.css`.
- Table View (`mail.threadpane.listview = 1`) with Default density (`mail.uidensity = 1`).
- Short dates in the message list: `MM/dd`, with a zero-width break before the year so the year can be clipped. Hover still shows the full date and time.
- Dark palette: neutral greys, one soft blue accent, rounded selection and hover, quiet splitters.
- Table-view rows: muted headers, bold unread, soft selected and hover colours.
- Optional column order for every folder that already has a `.msf` summary file:
  - `selectCol`, `flaggedCol`, `dateCol`
  - `accountCol` in Unified Folders only
  - `senderCol` in incoming folders, `recipientCol` in Sent, Drafts, Queue, and Templates
  - `subjectCol`, `junkStatusCol`
- Inbox folders keep `senderCol` even if they also carry a Sent flag.

## Files

| File | Role |
| --- | --- |
| [`user.js`](user.js) | Startup preferences for stylesheets, Table View, density, and short dates |
| [`chrome/userChrome.css`](chrome/userChrome.css) | Dark-only clean-look stylesheet for Thunderbird 162+ |
| [`scripts/apply_columns.py`](scripts/apply_columns.py) | Stdlib Marionette CLI: `survey`, `apply`, `verify`, `quit` |
| [`scripts/install_windows.py`](scripts/install_windows.py) | Windows installer with backup, restore, and relaunch |

## Safety notes

- **Back up first.** Copy the profile folder, or at least `user.js`, `chrome/userChrome.css`, `xulstore.json`, and the `.msf` indexes, before changing anything.
- **Quit Thunderbird fully** before installing or restoring files. Do not force-close `thunderbird.exe` or the Thunderbird process. A forced close can leave folder indexes inconsistent.
- **`mail.closeToTray`:** on Windows, Thunderbird can hide to the tray when the window is closed. If **When Thunderbird is closed, move it to the tray** is enabled, `thunderbird.exe` stays running. Use the tray icon's quit command, or File → Exit, and wait until the process is gone.
- `user.js` writes preferences at startup. Deleting `user.js` stops future overrides; values already stored in `prefs.js` stay until you reset them.
- `apply_columns.py` connects to Marionette on localhost. It reads account names, folder paths, column ids, and counts. It does **not** read message bodies or attachments.
- Start Thunderbird with Marionette only while you are applying or verifying columns. The Windows installer relaunches Thunderbird normally when it finishes.
- Marionette chrome scripts need system access. Launch with `--marionette` and set `MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1`. Newer builds may also accept `-remote-allow-system-access`.

## Find the profile folder

Thunderbird must be fully quit before you copy files into the profile.

| OS | Typical profile location |
| --- | --- |
| Windows | `%APPDATA%\Thunderbird\Profiles\<profile>\` |
| macOS | `~/Library/Thunderbird/Profiles/<profile>/` |
| Linux | `~/.thunderbird/<profile>/` |

In Thunderbird, **Help → Troubleshooting Information → Profile Folder → Open Folder** shows the exact path.

## Manual install (all OSes)

1. Quit Thunderbird completely and confirm the process is gone.
2. Back up the profile, or at least the look files and `.msf` indexes.
3. Copy [`user.js`](user.js) into the profile folder (beside `prefs.js`).
4. Create a `chrome` folder in the profile if it does not exist.
5. Copy [`chrome/userChrome.css`](chrome/userChrome.css) to `<profile>/chrome/userChrome.css`.
6. Start Thunderbird. Confirm Table View, Default density, and the dark clean look.
7. Optional column order:
   1. Quit Thunderbird again.
   2. Start it with Marionette, for example:

      ```bash
      # macOS
      MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 /Applications/Thunderbird.app/Contents/MacOS/thunderbird --marionette

      # Linux
      MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 thunderbird --marionette

      # Windows (PowerShell)
      $env:MOZ_REMOTE_ALLOW_SYSTEM_ACCESS = "1"
      & "$env:ProgramFiles\Thunderbird\thunderbird.exe" --marionette
      ```

   3. From this directory:

      ```bash
      python3 scripts/apply_columns.py survey
      python3 scripts/apply_columns.py apply
      python3 scripts/apply_columns.py verify
      python3 scripts/apply_columns.py quit
      ```

   4. Start Thunderbird normally.

### Column tool options

```text
python3 scripts/apply_columns.py --help
python3 scripts/apply_columns.py survey --port 2828
python3 scripts/apply_columns.py apply --port 2828 --widths dateCol:80,senderCol:240,recipientCol:240,accountCol:190
python3 scripts/apply_columns.py verify --port 2828
python3 scripts/apply_columns.py quit --port 2828
```

- `survey` prints saved column states and exits 0.
- `apply` writes the target order and widths, then checks the result.
- `verify` exits 0 only when every folder that has a summary file matches the target order. Folders with no `.msf` file yet are left unchanged.
- `quit` asks Thunderbird to exit. It does not kill the process.

## Windows automated install

`scripts/install_windows.py` is for Windows only. It never force-closes Thunderbird.

1. Install Python 3 and keep this `thunderbird-clean-look` folder together.
2. Preview the plan:

   ```powershell
   python scripts\install_windows.py --dry-run
   ```

3. Quit Thunderbird fully. If close-to-tray is on, quit from the tray or File → Exit.
4. Run the installer. It waits for Thunderbird to disappear, then continues:

   ```powershell
   python scripts\install_windows.py --timeout 600
   ```

Useful options:

| Option | Meaning |
| --- | --- |
| `--profile` | Profile folder, folder name, or `profiles.ini` name. If omitted, the default-release profile is used when that choice is unambiguous. |
| `--thunderbird` | Path to `thunderbird.exe` or its install folder. Defaults to the standard Program Files and Local AppData locations. |
| `--backup-dir` | Where to write the verified backup. Default: `%APPDATA%\Thunderbird\CleanLookBackups\<timestamp>\`. |
| `--timeout` | Seconds to wait for Thunderbird to quit. Default: 600. |
| `--dry-run` | Resolve paths and print the plan. No files are changed. |
| `--widths` | Optional widths passed to `apply_columns.py apply`. |
| `--port` | Marionette port. Default: 2828. |

What the installer does:

1. Waits until `thunderbird.exe` has been gone for a few seconds.
2. Copies `user.js`, `chrome/userChrome.css`, `xulstore.json` (when present), and every `.msf` index into the backup folder.
3. Re-reads each copy and checks SHA-256 against the original. Stops if any hash differs or Thunderbird started again.
4. Installs `user.js` and `chrome/userChrome.css`.
5. Starts Thunderbird with Marionette, runs `apply`, then asks Thunderbird to quit.
6. Starts Thunderbird with Marionette again, runs `verify`, then asks Thunderbird to quit.
7. If apply or verify fails, restores the backup.
8. Starts Thunderbird normally, without Marionette.

If the wait times out, nothing is changed.

## Undo and restore

1. Quit Thunderbird fully. Do not force-close it.
2. Restore look files from the backup:
   - Put the backed-up `user.js` back, or delete `<profile>/user.js` if there was none before.
   - Put the backed-up `chrome/userChrome.css` back, or delete `<profile>/chrome/userChrome.css` if there was none before.
3. To undo column order and widths, restore `xulstore.json` and the `.msf` files from the same backup. Thunderbird must stay quit while those files are copied.
4. Reset leftover preferences if you want the stock startup values. In **Settings → General → Config Editor**, reset or edit:
   - `toolkit.legacyUserProfileCustomizations.stylesheets`
   - `mail.threadpane.listview`
   - `mail.uidensity`
   - `intl.date_time.pattern_override.date_short`
   - `mail.threadpane.use_correspondents` (the column tool turns this off)
5. Start Thunderbird normally.

A Windows installer backup includes `manifest.json`, which lists copied files, SHA-256 hashes, and look files that were absent before the install.

## Requirements

- Thunderbird 162 or newer for the stylesheet selectors used here.
- Python 3.9+ for the scripts. No third-party packages.
- A local Marionette session for column survey, apply, and verify.
