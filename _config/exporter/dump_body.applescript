-- Pass 2 of the exporter: fetch one note's HTML body by id.
-- Called once per changed note: osascript dump_body.applescript "<note-id>".
-- Per-note body access is reliable (bulk "body of every note" errors -1741 on
-- large libraries), and only the few changed notes are fetched each run.

on run argv
	tell application "Notes"
		return body of note id (item 1 of argv)
	end tell
end run
