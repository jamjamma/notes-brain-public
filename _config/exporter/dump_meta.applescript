-- Pass 1 of the exporter: bulk-fetch lightweight metadata for every note.
-- One tab-separated line per note: id <TAB> ISO-modification-date <TAB> name.
-- No bodies here. Bulk metadata is tiny and returns in well under a second even
-- for 1200+ notes (id of every note is one Apple Event, not one per note).
-- Bodies are fetched per-note, only for changed notes, by dump_body.applescript.

tell application "Notes"
	set ids to id of every note
	set nms to name of every note
	set mods to modification date of every note
end tell

set lf to linefeed
set blocks to {}
repeat with i from 1 to count of ids
	set md to item i of mods
	set mo to text -2 thru -1 of ("0" & ((month of md) as integer))
	set dy to text -2 thru -1 of ("0" & ((day of md) as integer))
	set isoDate to ((year of md) as string) & "-" & mo & "-" & dy
	set end of blocks to (item i of ids) & tab & isoDate & tab & (item i of nms)
end repeat

set AppleScript's text item delimiters to lf
set out to blocks as text
set AppleScript's text item delimiters to ""
return out
