# RDE scripts

Run the link linter after each change to a script in this folder. Run it again before you tell the user to import a script.

```bash
python3 scripts/rde/_lint.py
```

- An `ERROR` line means that an import will fail on the website. Fix it, or give the user the import order from the line.
- A `WARNING` line means that the local file is older than the live page. An import of it removes values.
- Run `git pull` first. The linter reads the live pages from `records/`.
