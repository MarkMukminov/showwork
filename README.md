# showwork

A team website that shows the math of each calculation script: each step, each equation, and each source.

**Website:** https://markmukminov.github.io/showwork/

## On the website

| You want to | Do this |
|---|---|
| Check a result | Open a script. Click an answer to see what feeds it. Click a step to see its math and source. |
| Try other numbers | Open **Try other values**. This is test mode. The official values stay as they are. |
| See a trend | Open **Sweep**. Pick an answer, one or more inputs, and the ranges. |
| Replace official values | In test mode, click **Make these official**. The old version goes to the archive with its list of sign-offs. |
| Sign off | Open a value and click **Sign off**. This is optional. Nothing needs it. |
| Comment | Click **Comment** on a value, a section, or a script. |
| See how scripts connect | Click **Map**. |

## How saves work

The website has no server. To save a sign-off, a comment, or new official values:

1. The website opens GitHub with a small new file.
2. You click **Commit changes**.
3. About 1 minute later, reload the website.

Only people that you invite to the repository can commit to it. Anyone can read the website.

A sign-off expires if the number or its source changes. New official values clear all sign-offs.

## Add or change a script

Put a `.py` file in a folder inside `scripts/`. Upload it on GitHub, or push it with git. The website lists it by itself.

**No AI is necessary** for a file that uses showwork. For other code, ask an AI one time to rewrite it. The website page "Add a script" has the prompt. Then read the result yourself, and compare each quote with its source.

To change a script, click **Edit on GitHub** on its page.

## Chain scripts

One script can take a number from another script:

```python
mdot = sheet.use("rde_chamber", "mdot", why="The chamber sets the flow.")
```

If the first script fails a check on that number, the second script shows the failure too. `scripts/rde/test_burn.py` is an example.

## Run it on your computer

Open the website:

```bash
python3 run.py
```

Or print the answers of one script and open its page:

```bash
python3 run.py rde/rde_chamber
```

You do not install a package. The pages need the internet.

## What a page proves

| It proves | It does not prove |
|---|---|
| The code computed the equation that you see. | The equation is right for your engine. |
| Each number comes from an input or an earlier step. | Each input is right. |
| The units of each step agree. | The source says what the script claims. |

For the right column, use checks (`sheet.check`) and sign-offs by people.

## Limits

- An equation can use `+ - * / **`, `sqrt`, `exp`, `log`, and `pi`.
- It does not trace loops, solvers, or simulation codes.
- A range comes only from inputs that have `bounds`. It does not include the spread inside an equation, such as 12 ± 5.
- A sweep changes inputs. It does not run the checks again at each point.
- The website runs the scripts in your browser. Invite only people that you trust.

## Files

| File | Contents |
|---|---|
| `scripts/` | Your calculations, in folders. |
| `records/` | Sign-offs, comments, and old versions. One file for each. |
| `showwork.py` | The math: units, equations, checks, chains. |
| `showwork_page.py` | The layout of a script page. |
| `showwork_site.py` | Home page, map, sweeps, and saves. |
| `index.html`, `site/`, `files.json` | The website. |
| `run.py` | Runs it on your computer. |
| `test_showwork.py` | The tests: `python3 test_showwork.py` |
