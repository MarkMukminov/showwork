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
