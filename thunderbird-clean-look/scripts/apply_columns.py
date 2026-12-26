#!/usr/bin/env python3
"""Survey, apply, and verify Thunderbird message-list column order over Marionette.

Stdlib only. Talks to a local Marionette port and inspects folder column
metadata (column ids, visibility, order, and saved widths). Never reads
message bodies, headers as mail content, or attachments.

Column order written by `apply`:
  selectCol, flaggedCol, dateCol,
  accountCol (Unified Folders / smart mailboxes only),
  senderCol (incoming folders) or recipientCol (Sent, Drafts, Queue, Templates),
  subjectCol, junkStatusCol

Inbox folders stay on senderCol even if they also carry a Sent flag.

Examples:
  python apply_columns.py survey
  python apply_columns.py apply --widths dateCol:80,senderCol:240,recipientCol:240,accountCol:190
  python apply_columns.py verify
  python apply_columns.py quit
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import time
from typing import Any

DEFAULT_PORT = 2828
DEFAULT_WIDTHS = "dateCol:80,senderCol:240,recipientCol:240,accountCol:190"
CONNECT_TIMEOUT = 180
SCRIPT_TIMEOUT_MS = 180000

# Servers plus Unified Folders (smart mailboxes), without duplicating a server
# that is already in allServers.
SERVERS_JS = r"""[...MailServices.accounts.allServers, ...(() => { let x = null; try { x = MailServices.accounts.findServer("nobody", "smart mailboxes", "none"); } catch (e) {} return x && !MailServices.accounts.allServers.some(y => y.key == x.key) ? [x] : []; })()]"""

HELP_JS = r"""
const OUTF = Ci.nsMsgFolderFlags.SentMail | Ci.nsMsgFolderFlags.Drafts | Ci.nsMsgFolderFlags.Queue | Ci.nsMsgFolderFlags.Templates;
const isInbox = f => /^inbox$/i.test(f.name) || f.getFlag(Ci.nsMsgFolderFlags.Inbox);
const isOut = f => !isInbox(f) && f.isSpecialFolder(OUTF, true);
const isShared = f => f.URI.startsWith("mailbox://nobody@smart");
const visOf = st => Object.keys(st).filter(k => st[k].visible).sort((a, b) => st[a].ordinal - st[b].ordinal);
const orderFor = f => ["selectCol", "flaggedCol", "dateCol", ...(isShared(f) ? ["accountCol"] : []), isOut(f) ? "recipientCol" : "senderCol", "subjectCol", "junkStatusCol"];
"""

STATE_JS = HELP_JS + r"""
const rows = [];
for (const s of SERVERS_) {
  for (const f of s.rootFolder.descendants) {
    let db = false; try { db = f.summaryFile.exists(); } catch (e) {}
    let vis = null, status;
    if (!db) status = "nodb";
    else {
      try {
        const cs = f.msgDatabase.dBFolderInfo.getCharProperty("columnStates"); f.msgDatabase = null;
        if (!cs) status = "default";
        else { vis = visOf(JSON.parse(cs)); status = JSON.stringify(vis) == JSON.stringify(orderFor(f)) ? "ok" : "other"; }
      } catch (e) { status = "err"; vis = [String(e).slice(0, 80)]; }
    }
    let path = f.URI.replace(/^[^:]+:\/\/[^\/]*\/?/, ""); try { path = decodeURIComponent(path); } catch (e) {}
    rows.push({server: s.prettyName, path: path || f.name, outgoing: isOut(f), sentflag: isInbox(f) && f.isSpecialFolder(OUTF, true), status, vis: vis ? vis.join(",") : null});
  }
}
return rows;
""".replace("SERVERS_", SERVERS_JS)

WRITE_JS = HELP_JS + r"""
const TPC = ChromeUtils.importESModule("chrome://messenger/content/ThreadPaneColumns.mjs", {global: "current"}).ThreadPaneColumns;
const out = {written: 0, nodb: 0, err: []};
for (const s of SERVERS_) {
  for (const f of s.rootFolder.descendants) {
    let db = false; try { db = f.summaryFile.exists(); } catch (e) {}
    if (!db) { out.nodb++; continue; }
    try {
      const info = f.msgDatabase.dBFolderInfo;
      const cs = info.getCharProperty("columnStates");
      const st = {};
      for (const c of TPC.getDefaultColumns(f)) st[c.id] = {visible: !c.hidden, ordinal: c.ordinal};
      if (cs) Object.assign(st, JSON.parse(cs));
      const order = orderFor(f);
      const rest = Object.keys(st).filter(k => !order.includes(k)).sort((a, b) => st[a].ordinal - st[b].ordinal);
      const n = {};
      [...order, ...rest].forEach((k, i) => { n[k] = {visible: i < order.length, ordinal: i}; });
      info.setCharProperty("columnStates", JSON.stringify(n));
      f.msgDatabase.commit(Ci.nsMsgDBCommitType.kLargeCommit);
      f.msgDatabase = null;
      out.written++;
    } catch (e) { out.err.push(s.prettyName + "/" + f.name + ": " + String(e).slice(0, 80)); }
  }
}
return out;
""".replace("SERVERS_", SERVERS_JS)

INFO_JS = r"""
const servers = [...MailServices.accounts.allServers, ...(() => { let x = null; try { x = MailServices.accounts.findServer("nobody", "smart mailboxes", "none"); } catch (e) {} return x && !MailServices.accounts.allServers.some(y => y.key == x.key) ? [x] : []; })()].map(s => ({name: s.prettyName, type: s.type, root: s.rootFolder.URI.split(":")[0]}));
const dialogs = [];
for (const w of Services.wm.getEnumerator(null)) {
  const t = w.document.documentElement.getAttribute("windowtype");
  if (t != "mail:3pane") dialogs.push(String(t));
}
const pane = window.gTabmail && window.gTabmail.currentAbout3Pane;
return {
  version: Services.appinfo.version,
  profileLeaf: PathUtils.filename(PathUtils.profileDir),
  correspondents: Services.prefs.getBoolPref("mail.threadpane.use_correspondents"),
  listview: Services.prefs.getIntPref("mail.threadpane.listview", -1),
  widths: Services.xulStore.getValue("chrome://messenger/content/messenger.xhtml", "columns", "widths"),
  servers, otherWindows: dialogs,
  currentFolder: pane && pane.gFolder ? pane.gFolder.server.prettyName + "/" + pane.gFolder.name : null,
  folderModes: pane && pane.folderPane ? pane.folderPane.activeModes : null,
  size: [window.outerWidth, window.outerHeight],
};
"""


class MarionetteError(RuntimeError):
    """Raised when the local Marionette session cannot complete a command."""


class Marionette:
    """Minimal Marionette client using the length-prefixed JSON protocol."""

    def __init__(self, port: int) -> None:
        try:
            self.sock = socket.create_connection(("127.0.0.1", port), timeout=CONNECT_TIMEOUT)
        except OSError as exc:
            raise MarionetteError(
                f"Could not connect to Marionette on 127.0.0.1:{port}. "
                "Start Thunderbird with --marionette and MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1."
            ) from exc
        self.msg_id = 0
        self._recv()  # handshake
        self.cmd("WebDriver:NewSession", {})
        self.cmd("Marionette:SetContext", {"value": "chrome"})
        handles = self.cmd("WebDriver:GetWindowHandles", {})
        if isinstance(handles, dict):
            handles = handles.get("value", handles)
        found = False
        for handle in handles:
            self.cmd("WebDriver:SwitchToWindow", {"handle": handle, "focus": False})
            try:
                window_type = self.js(
                    "return window.document.documentElement.getAttribute('windowtype');"
                )
            except Exception:
                continue
            if window_type == "mail:3pane":
                found = True
                break
        if not found:
            self.close()
            raise MarionetteError("No Thunderbird mail:3pane window was found.")

    def _recv(self) -> Any:
        buf = b""
        while b":" not in buf:
            chunk = self.sock.recv(1)
            if not chunk:
                raise EOFError("marionette closed")
            buf += chunk
        length = int(buf.split(b":")[0])
        data = buf.split(b":", 1)[1]
        while len(data) < length:
            chunk = self.sock.recv(length - len(data))
            if not chunk:
                raise EOFError("marionette closed")
            data += chunk
        return json.loads(data)

    def cmd(self, name: str, params: dict[str, Any]) -> Any:
        self.msg_id += 1
        payload = json.dumps([0, self.msg_id, name, params]).encode()
        self.sock.sendall(str(len(payload)).encode() + b":" + payload)
        reply = self._recv()
        if reply[2] is not None:
            raise MarionetteError(name + " error: " + json.dumps(reply[2])[:300])
        return reply[3]

    def js(self, script: str, *args: Any) -> Any:
        result = self.cmd(
            "WebDriver:ExecuteScript",
            {
                "script": script.strip(),
                "args": list(args),
                "newSandbox": False,
                "sandbox": None,
            },
        )
        return result.get("value") if isinstance(result, dict) else result

    def ajs(self, script: str, *args: Any, timeout: int = SCRIPT_TIMEOUT_MS) -> Any:
        result = self.cmd(
            "WebDriver:ExecuteAsyncScript",
            {
                "script": script.strip(),
                "args": list(args),
                "newSandbox": False,
                "sandbox": None,
                "scriptTimeout": timeout,
            },
        )
        return result.get("value") if isinstance(result, dict) else result

    def close(self) -> None:
        try:
            self.cmd("WebDriver:DeleteSession", {})
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


def emit(*parts: Any) -> None:
    print(*[json.dumps(part) if not isinstance(part, str) else part for part in parts], flush=True)


def summarize(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    per: dict[str, dict[str, int]] = {}
    for row in rows:
        counts = per.setdefault(
            row["server"], {"ok": 0, "other": 0, "default": 0, "nodb": 0, "err": 0}
        )
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return per


def show(rows: list[dict[str, Any]], label: str) -> None:
    emit("== " + label)
    for server, counts in summarize(rows).items():
        emit("  ", server, counts)
    layouts: dict[str, int] = {}
    for row in rows:
        if row["status"] == "ok" and row["vis"]:
            layouts[row["vis"]] = layouts.get(row["vis"], 0) + 1
    for layout, count in layouts.items():
        emit("   layout", count, layout)
    emit("   inboxes flagged as sent folders:", [row["server"] for row in rows if row["sentflag"]])
    for row in rows:
        if row["status"] in ("other", "err"):
            prefix = "(outgoing) " if row["outgoing"] else ""
            emit("     ", row["server"] + "/" + row["path"], prefix + row["status"], row["vis"])


def verify_ok(rows: list[dict[str, Any]]) -> bool:
    """True when every folder that has a summary file matches the target order."""
    return all(row["status"] in ("ok", "nodb") for row in rows)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Survey, apply, or verify Thunderbird message-list column order over "
            "local Marionette. Prints account names, folder paths, column ids, and "
            "counts only. Never reads message contents."
        )
    )
    parser.add_argument(
        "mode",
        choices=("survey", "apply", "verify", "quit"),
        help="survey: report saved column states; apply: write the clean-look "
        "column order and widths; verify: confirm the saved order; quit: ask "
        "Thunderbird to exit",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Marionette port (default: {DEFAULT_PORT})",
    )
    parser.add_argument(
        "--widths",
        default=DEFAULT_WIDTHS,
        help="Column widths written by apply, as id:px pairs "
        f"(default: {DEFAULT_WIDTHS})",
    )
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> int:
    client = Marionette(args.port)
    try:
        info = client.js(INFO_JS)
        emit("info", info)
        if args.mode in ("survey", "verify"):
            rows = client.js(STATE_JS)
            show(rows, "saved column states")
            if args.mode == "verify" and not verify_ok(rows):
                emit("verify failed: one or more folders do not match the target column order")
                return 1
            return 0
        if args.mode == "apply":
            show(client.js(STATE_JS), "saved column states BEFORE")
            client.js(
                "Services.prefs.setBoolPref('mail.threadpane.use_correspondents', false); return true;"
            )
            emit(
                "park on account root",
                client.js(
                    "const p = window.gTabmail.currentAbout3Pane; "
                    "p.displayFolder(p.gFolder.rootFolder); return true;"
                ),
            )
            time.sleep(2)
            written = client.js(WRITE_JS)
            emit("written", written)
            emit(
                "widths before",
                client.js(
                    "return Services.xulStore.getValue("
                    "'chrome://messenger/content/messenger.xhtml','columns','widths');"
                ),
            )
            emit(
                "widths now",
                client.js(
                    "Services.xulStore.setValue("
                    "'chrome://messenger/content/messenger.xhtml','columns','widths', arguments[0]); "
                    "return Services.xulStore.getValue("
                    "'chrome://messenger/content/messenger.xhtml','columns','widths');",
                    args.widths,
                ),
            )
            rows = client.js(STATE_JS)
            show(rows, "saved column states AFTER")
            if isinstance(written, dict) and written.get("err"):
                emit("apply failed: one or more folders could not be written")
                return 1
            if not verify_ok(rows):
                emit("apply finished, but some folders still do not match the target order")
                return 1
            return 0
        if args.mode == "quit":
            try:
                client.ajs(
                    "const done = arguments[arguments.length-1]; "
                    "Services.startup.quit(Ci.nsIAppStartup.eAttemptQuit); done(true);",
                    timeout=10000,
                )
            except Exception as exc:
                emit("quit sent", str(exc)[:120])
            emit("quit requested")
            return 0
        return 2
    finally:
        client.close()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        return run(args)
    except (MarionetteError, OSError, EOFError, json.JSONDecodeError) as exc:
        emit("error", str(exc))
        return 2


if __name__ == "__main__":
    sys.exit(main())
