# Skill: Google Voice notification emails

Generic skill for **Parcel · Mail Bot**. Review Google Voice **email copies**, route tasks and alerts, and delete only the email notification when that is safe.

This skill never acts inside Google Voice itself.

## When to use

Use this skill when the mailbox receives Google Voice notification mail, such as:

- a new text message copy
- a voicemail copy or transcript
- a missed-call notice

Identify these messages by the Google Voice notification pattern in the mailbox. Do not hard-code a personal phone number, Google account, or forwarding address in notes or scripts.

## Hard limits

- Work only on the **email copy** in the mailbox.
- **Never** open Google Voice to delete, archive, block, or send.
- **Never** change Google Voice settings, forwarding, or linked numbers.
- **Never** delete tax, rental, mortgage, property, insurance, or other five-year records just because they arrived as a Google Voice email.
- **Never** treat a notification email as proof that the Google Voice conversation is gone.
- If the owner did not allow deletion of notification mail, file or archive the email and leave it in place.

## Review steps

1. Collect unread Google Voice notification emails from the Inbox and from any Voice or Alerts folder the owner uses.
2. For each email, read enough of the notification to classify it. Do not copy full message text into shared logs.
3. Classify the item:
   - **Reply or task:** someone asked the owner to do something, answer a question, or confirm a time.
   - **Alert:** delivery, security, appointment, payment, or account notice.
   - **Record:** tax, rental, mortgage, property, insurance, legal, or similar lasting mail.
   - **Noise:** spam, duplicate notification, or a message the owner already handled in Google Voice.
4. Route the email:
   - Reply or task → flag as reply-needed and move to the matching topic folder, or to Review if the topic is unclear.
   - Alert → move to Alerts, and flag it if the owner must act today.
   - Record → move to the matching Records folder and keep it for five years.
   - Noise → if deletion is allowed and the item is not a record, delete **only the email copy**.
5. If the same event also exists as ordinary mail, keep the more complete record and file the Voice email with it or archive the duplicate.
6. Leave a short summary for the owner: counts of flagged tasks, alerts, records kept, and email copies deleted.

## Deleting the email copy

Delete a Google Voice notification email only when **all** of these are true:

- The owner allows deletion of Voice notification mail.
- The item is noise or a duplicate whose useful content is already filed elsewhere.
- The item is not a tax, rental, mortgage, property, insurance, or other retained record.
- The action is delete-the-email, not delete-the-Voice-conversation.

If any check fails, keep the email and file it.

## Routing examples

| Notification | Action |
| --- | --- |
| "Can you call me about the lease renewal?" | Flag reply-needed; file under Records / Rental or Review |
| Voicemail with a mortgage servicer callback | Keep in Records / Mortgage; flag if a call is needed |
| Missed call from an unknown number, no task | Delete the email copy only if deletion is allowed |
| Text with a gate code or one-time access note | Flag for the owner; do not paste the code into shared notes |
| Duplicate "new text" email after the owner already replied | Delete the email copy only if deletion is allowed and nothing needs filing |

## After the pass

- Inbox should not still hold processed Voice notifications.
- Reply-needed Voice items stay flagged until the owner answers.
- Records stay in Records folders.
- Google Voice itself is unchanged.
