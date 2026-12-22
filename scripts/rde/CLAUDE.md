# RDE scripts

Run the link linter after each change to a script in this folder. Run it again before you tell the user to import a script.

```bash
python3 scripts/rde/_lint.py
```

- An `ERROR` line means that an import will fail on the website. Fix it, or give the user the import order from the line.
- A `WARNING` line means that the local file is older than the live page. An import of it removes values.
- Run `git pull` first. The linter reads the live pages from `records/`.

## Sources

- A source that is a file in `sources/` gets `file="sources/<name>"` in its `Source(...)`.
- Copy `quote=` exactly from that file. The website highlights this text.
- Never write a quote from memory. If you did not read the file, leave `quote` empty.
- Never invent a file path, a source, or a quote.
- If the file of a source is not in `sources/`, ask the user to add it. Do not cite it without a file.
- A web page such as NIST or CODATA stays a `url=`, with no file.
- The repo is public. Ask before you add a file. Add only the title page and the cited pages, and list them in `sources/index.json`.
- The linter above fails if a `file=` does not exist or a quote is not in its file.

## Not verified until sourced or signed off

Each script calls `sheet.require_sources()` after `sheet = Sheet(...)`. A starting value
is then "Not verified" until its `Source` has a `file=` or a `url=`, or a person signs
it off. A new script needs this line too.

## Yes-or-no checks show their numbers

A check must never show `1`, `0`, `met`, or `NOT met` alone. Show the numbers, so a person sees why it passes or fails.

- A number against a limit: write a `Rule` that compares two values with `<`, `>`, `<=` or `>=`. The page prints both numbers with the true sign, for example `19 m/s ≤ 102 m/s`. The rule needs no `tag`.
- A fill height, a gap, or a port speed uses this form too: `fill height > min height`, with the real numbers in place of the words.
- A standard part, such as an O-ring: add the part value to the rule names. Give the rule `said=` so the text shows the part number, for example `AS568-154 fits, inner seal`.
- A rule that is not a simple comparison, such as "CAD diameters give the gap": give the rule `said=`. The function takes `u` (name to Value) and `met`. It returns the numbers, for example `3.4 mm = 3.4 mm`. Use `u[name].plain` for a number with its unit.
- Do not write `yes_no`, `tag=yes_no`, or a flag that only prints `met`. The test `test_the_real_checks_print_numbers` fails if a check prints 1 or 0.

## Records that I write

- Set `"name": "Mark"` on every record that I upload. Mark is the responsible person. Never use "Claude".
- Make the record with `showwork_site.new_record(...)`. It takes the id from the clock (UTC).
- If I must write an id by hand, take it from `date -u +%Y%m%d-%H%M%S`. Never invent a later time: the newest id wins, so an id from the future hides every real edit after it. A test fails on this.
- An edit is a new record with `"trade": <key of the first record>`. Do not change an old record in place.
