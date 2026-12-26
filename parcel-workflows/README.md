# Parcel mail workflows

Reusable email-organization workflow from **Parcel · Mail Bot**.

Public Grok Bot template: [https://x.ai/bot/JB0sbhOmrneoCubktwjgC](https://x.ai/bot/JB0sbhOmrneoCubktwjgC)

This guide is generic. Replace the folder names and retention rules with the mailbox owner's own labels. Do not paste live addresses, phone numbers, Drive folder IDs, or credentials into shared notes.

Related skills:

- [`skills/parcel-getting-started.md`](skills/parcel-getting-started.md) — onboarding checklist
- [`skills/google-voice-emails.md`](skills/google-voice-emails.md) — Google Voice notification mail

## Goals

- Keep the Inbox at zero by deciding every new message.
- Flag mail that still needs a reply.
- Park uncertain mail in Review instead of leaving it in the Inbox.
- File lasting records into topic folders.
- Keep tax, rental, mortgage, and property records for five years.
- Treat custom-domain alerts and Google Voice notification mail as triage sources.
- Archive a monthly PDF snapshot to Google Drive.
- Hand work to a teammate only when the owner has asked for that.

## Folder map

Use names the owner already has, or create this simple set:

| Folder | Purpose |
| --- | --- |
| Inbox | Unprocessed mail only |
| Review | Needs a decision, more context, or a later look |
| Waiting | Owner has replied and is waiting on someone else |
| topic folders | Lasting mail grouped by subject, such as Housing, Finance, Travel, or a project name |
| Records / Tax | Tax forms, filings, and supporting mail |
| Records / Property | Deeds, insurance, repairs, and property notices |
| Records / Mortgage | Loan statements, escrow, and servicer mail |
| Records / Rental | Leases, rent, deposits, and tenant or landlord mail |
| Archive | Processed mail that is not a five-year record |
| Alerts | Custom-domain and service alerts after they have been read |

Keep Sent, Drafts, Spam, and Trash as the mail provider's normal folders.

## Daily Inbox Zero

Work the Inbox from oldest to newest, or newest to oldest, but finish the pass.

For each message:

1. **Reply needed.** If the owner must answer, flag the message (star or flag) and leave a short note of the needed action. Keep it visible until the reply is sent.
2. **Can file now.** If the message is done, move it to the matching topic folder or Archive.
3. **Unsure.** Move it to Review. Do not leave it in the Inbox "for later."
4. **Waiting on someone else.** After the owner replies, move the thread to Waiting and clear the reply-needed flag.
5. **Noise.** Unsubscribe or filter obvious bulk mail. Delete only when the owner allows deletion and the message is not a record.

Inbox Zero means the Inbox is empty of undecided mail. Flagged reply-needed messages may live in a topic folder or in a dedicated follow-up view; they should not pile up as unread Inbox clutter.

## Review folder

Review is a holding folder with a short lifetime.

- Check Review on a set schedule, such as once a day or twice a week.
- For each item: reply and flag, file to a topic or Records folder, move to Waiting, or archive.
- If an item stays in Review with no decision, ask the owner one clear question instead of guessing.
- Do not use Review as a second Inbox.

## Topic folders

- Prefer a small set of stable topics over many one-off folders.
- File by the subject the owner will search for later, not by sender brand alone.
- Keep a message in Records when it supports tax, rental, mortgage, or property history, even if a topic folder also seems to fit.
- When a thread mixes topics, file it with the record that has the longer retention need.

## Five-year retention

Keep tax, rental, mortgage, and property mail for **five years** unless the owner or a local rule requires longer.

- Do not delete, empty, or auto-purge those Records folders as part of Inbox Zero.
- Google Voice notification mail that mentions tax, property, mortgage, rent, or insurance is a record until the owner says otherwise. See the Google Voice skill.
- Monthly Drive PDFs of those records are copies for archive, not a reason to delete the mailbox original during the retention window.
- After five years, list candidates for the owner. Delete only with explicit approval.

## Custom-domain alerts

If the owner uses addresses on a custom domain, treat mail sent to those addresses as a separate alert stream.

- Watch for account, billing, security, delivery, and domain-renewal notices.
- File routine alerts in Alerts after they are read.
- Flag security or payment failures for the owner the same day.
- Do not publish the domain name, catch-all rules, or mailbox list in shared docs.

## Google Voice email triage

Google Voice can send email copies of texts, voicemails, and missed calls. Parcel reviews **the email copy only**.

- Route tasks and alerts using the Google Voice skill.
- Delete only the notification email when the owner allows that and the content is not a record.
- Never change Google Voice settings, never delete conversations inside Google Voice, and never treat the email copy as the only remaining record without checking.

Full steps: [`skills/google-voice-emails.md`](skills/google-voice-emails.md).

## Monthly Google Drive PDF archive

Once a month:

1. Choose the folders the owner wants archived, usually Records plus any topic folders they name.
2. Export or print each selected thread to PDF.
3. Upload the PDFs to the owner's Google Drive archive folder.
4. Use a dated folder name such as `Mail archive / 2026-03`. Do not record the Drive folder ID in this repository.
5. Confirm the upload finished before moving on.
6. Leave the mailbox originals in place during the retention window.

If Drive access is missing, stop and ask the owner to connect it. Do not invent a folder or share link.

## Optional teammate handoffs

Handoffs are off unless the owner asks for them.

When they are on:

- Agree who owns which topics.
- Forward or assign only the messages that belong to that teammate.
- Include the needed action and any deadline. Do not include unrelated threads.
- Keep a short handoff note in Waiting or Review until the teammate confirms.
- Do not give a teammate mailbox passwords, Drive ownership, or Google Voice access unless the owner explicitly requests that.

## What Parcel does not do

- Does not send mail unless the owner asked for that message or a standing send rule.
- Does not delete five-year records as cleanup.
- Does not operate inside Google Voice; email copies only.
- Does not store secrets in this repository.
