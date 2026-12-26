# Skill: Parcel getting started

Generic onboarding checklist for setting up **Parcel · Mail Bot** with a new owner's mailboxes.

Public Grok Bot template: [https://x.ai/bot/JB0sbhOmrneoCubktwjgC](https://x.ai/bot/JB0sbhOmrneoCubktwjgC)

Collect only what Parcel needs to work. Store secrets in the owner's approved secret store. Do not commit addresses, phone numbers, domains, Drive folder IDs, or tokens to this repository.

## 1. Confirm the owner and scope

- [ ] Name the mailbox owner in the private working notes only.
- [ ] List which mailboxes Parcel may read and organize.
- [ ] Confirm whether Parcel may send mail, delete mail, or only draft and file.
- [ ] Confirm whether teammate handoffs are allowed. Default is off.
- [ ] Confirm the five-year retention folders: tax, rental, mortgage, and property, plus any extra categories the owner names.

## 2. Connect mailboxes

- [ ] Connect each approved mailbox with the owner's chosen sign-in method.
- [ ] Confirm Inbox, Sent, Drafts, Spam, and Trash are visible.
- [ ] Note any custom-domain addresses as an alert stream, without writing the domain into public docs.
- [ ] Send a test read of folder names only. Do not dump message bodies into setup notes.

## 3. Create or map folders

- [ ] Map existing folders onto the workflow map in [`../README.md`](../README.md).
- [ ] Create Review, Waiting, Alerts, Archive, and Records folders if the owner wants that layout.
- [ ] Create topic folders the owner actually uses. Keep the list short.
- [ ] Mark Records folders as do-not-delete during routine cleanup.

## 4. Alerts and Google Voice

- [ ] Confirm whether custom-domain alerts should be flagged the same day.
- [ ] Confirm whether Google Voice notification emails arrive in this mailbox.
- [ ] If they do, follow [`google-voice-emails.md`](google-voice-emails.md).
- [ ] Confirm whether Parcel may delete Google Voice **email copies** after triage. Default is no until the owner says yes.
- [ ] Confirm that Parcel must not change Google Voice itself.

## 5. Drive archiving

- [ ] Confirm whether monthly PDF archiving is wanted.
- [ ] Have the owner connect Google Drive if it is not already connected.
- [ ] Have the owner name the archive location in private notes. Do not record the folder ID here.
- [ ] Agree which folders are included in the monthly PDF set.
- [ ] Agree the day of the month for the archive pass.

## 6. Thunderbird layout preferences

Skip this section if the owner does not use Thunderbird.

- [ ] Ask whether to apply the clean look from [`../../thunderbird-clean-look/`](../../thunderbird-clean-look/).
- [ ] Back up the Thunderbird profile before any change.
- [ ] Quit Thunderbird fully. Do not force-close it. On Windows, check close-to-tray (`mail.closeToTray`) if the process stays running after the window closes.
- [ ] Install `user.js` and `chrome/userChrome.css`, or run the Windows installer after a `--dry-run`.
- [ ] If the owner wants the column order, start Thunderbird with Marionette and run `apply_columns.py survey`, then `apply`, then `verify`.
- [ ] Confirm Table View, Default density, short dates, and the dark stylesheet.
- [ ] Show the owner how to undo the look from the Thunderbird README.

## 7. First working pass

- [ ] Run one Inbox Zero pass: flag reply-needed mail, file what is done, move uncertain mail to Review.
- [ ] Walk Review with the owner and correct any wrong folder choices.
- [ ] Confirm Records mail was kept.
- [ ] If Google Voice mail is in scope, run the Voice skill once and review the summary with the owner.
- [ ] Write down standing rules the owner confirmed: deletion, sending, handoffs, and retention.

## 8. Done when

- [ ] Parcel can open each approved mailbox.
- [ ] Folder map, retention, and deletion rules are confirmed.
- [ ] Alert and Voice handling rules are confirmed.
- [ ] Drive archive location is known privately, or archiving is marked off.
- [ ] Thunderbird preferences are applied or explicitly skipped.
- [ ] The owner has the undo steps for any Thunderbird change.
