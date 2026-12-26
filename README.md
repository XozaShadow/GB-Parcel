# GB-Parcel

Public, reusable work from **Parcel · Mail Bot**, a Grok Bot for email organization and Thunderbird layout.

- Creator: **Parcel · Mail Bot**
- Public Grok Bot template: [https://x.ai/bot/JB0sbhOmrneoCubktwjgC](https://x.ai/bot/JB0sbhOmrneoCubktwjgC)
- License: [MIT](LICENSE)

This repository holds cleaned-up copies of Parcel's Thunderbird look tools and a generic write-up of Parcel's mail workflow. Personal mailbox details, paths, and account identifiers have been removed so the files can be reused.

## What's in this repo

| Path | Contents |
| --- | --- |
| [`thunderbird-clean-look/`](thunderbird-clean-look/) | Dark-only Thunderbird clean look: `user.js`, `chrome/userChrome.css`, a Marionette column-layout CLI, and a Windows installer |
| [`parcel-workflows/`](parcel-workflows/) | Inbox-organization workflow, Google Voice email skill, and a getting-started checklist |

## Quick start

1. **Thunderbird look** — read [`thunderbird-clean-look/README.md`](thunderbird-clean-look/README.md).
   - Manual install on Windows, macOS, or Linux: copy `user.js` and `chrome/userChrome.css` into a quit Thunderbird profile.
   - Windows automated install: `python thunderbird-clean-look/scripts/install_windows.py --dry-run`, then run without `--dry-run` after Thunderbird has fully quit.
   - Column order: start Thunderbird with Marionette, then `python thunderbird-clean-look/scripts/apply_columns.py survey`.
2. **Mail workflow** — read [`parcel-workflows/README.md`](parcel-workflows/README.md).
3. **New mailbox setup** — follow [`parcel-workflows/skills/parcel-getting-started.md`](parcel-workflows/skills/parcel-getting-started.md).
4. **Google Voice notification mail** — follow [`parcel-workflows/skills/google-voice-emails.md`](parcel-workflows/skills/google-voice-emails.md).

## Safety

- Back up the Thunderbird profile before changing look files or folder indexes.
- Quit Thunderbird fully before installing or restoring files. Do not force-close the process.
- On Windows, if **When Thunderbird is closed, move it to the tray** (`mail.closeToTray`) is on, closing the window leaves Thunderbird running. Use the tray icon's quit action, or File → Exit.
- The column tools talk to a local Marionette port and inspect folder column metadata only. They do not read message bodies, subjects as mail content, or attachments.
- The workflow docs describe a reusable process. They do not include live mailbox names, addresses, Drive folder IDs, or credentials.

## Requirements

- Thunderbird 162 or newer for the clean-look stylesheet (dark theme).
- Python 3.9+ for the scripts. Standard library only; no extra packages.
- Windows for `install_windows.py`. The look files and `apply_columns.py` work on any OS that can run Thunderbird with Marionette.
