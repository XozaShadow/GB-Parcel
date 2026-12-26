// Thunderbird clean look.
// Delete this file to stop applying these preferences on startup.
// Values already written stay in prefs.js until they are reset. See the
// undo notes in thunderbird-clean-look/README.md.

// Allow userChrome.css from the profile chrome folder.
user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);

// 1 = Table view (single-line rows)
user_pref("mail.threadpane.listview", 1);

// 1 = Default density
user_pref("mail.uidensity", 1);

// Short dates in the message list: month/day, with a hidden break before the year.
user_pref("intl.date_time.pattern_override.date_short", "MM/dd\u200B/yyyy");
