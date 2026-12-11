# showwork

A team website that shows the math of each calculation script: each step, each equation, and each source.

**Website:** https://markmukminov.github.io/showwork/

**New here?** Take the [tutorial](https://markmukminov.github.io/showwork/#/tutorial). It uses a practice calculation about an electric bike, so you can click everything. Nothing there gets saved.

## On the website

| You want to | Do this |
|---|---|
| Check a result | Open a script. Click an answer to see what feeds it. Click a step to see its math and source. |
| Try other numbers | Open **Try other values**. This is test mode. The official values stay as they are. |
| See a trend | Open **Sweep**. Pick an answer, one or more inputs, and the ranges. |
| Replace official values | In test mode, click **Make these official**. The old version goes to the archive with its list of sign-offs. |
| Sign off | Open a value and click **Sign off**. This is optional. Nothing needs it. |
| Comment | Click **Comment** on a value, a section, or a script. Pick a type, such as **Sus**. |
| Flag a problem | Open a value and click **Flag**. The value and everything after it show your warning or failure. |
| Pass a failed check | Open the check and click **Accept anyway**. Your name and reason stay on the page. |
| Get a missing value | Click **Quests**. Claim one, get the value, and sign off to earn a trophy. |
| See how scripts connect | Click **Map**. |
| Know what an icon means | Point at it, or tap it. |
| Claim a character | Click **Sign in**. Pick a Mario character, type your name, and click **Claim**. Then click **Save it for my team**, so nobody else takes it. There is no password. |

## How saves work

The website has no server. To save a sign-off, a comment, or new official values:

1. The website opens GitHub with a small new file.
2. You click **Commit changes**.
3. About 1 minute later, reload the website.

Only people that you invite to the repository can commit to it. Anyone can read the website.

A sign-off expires if the number or its source changes. An accepted check expires if its numbers change. New official values clear all sign-offs and accepted checks.

## Callouts

| Type | Icon | Meaning |
|---|---|---|
| Sus | Among Us crewmate | This looks suspicious. |
| Look at this | Eye of Sauron | Someone must check this. |
| I predict | Magic 8-Ball | The number or range that you expect. The page says if you called it. |
| Question | Mario ? block | You want to know something. |
| Idea | 1-Up mushroom | You have a suggestion. |
| Flag: warning | Banana peel | "I have a bad feeling about this" |
| Flag: failed | Red shell | "Houston, we have a problem" |
| Accepted check | Sunglasses | A person passed it. |

**Sus**, **Look at this**, and **Question** stay at the top of the page until someone clicks **Done**.

## Quests

A quest is a value that the team still needs. Each input with `bounds` is a quest. Anyone can also add one.

1. Click **Claim it**.
2. Get the value by test, simulation, or research.
3. Click **I got it**. Type the value, the proof, and your name.

You get a trophy for the method: MythBuster (test), Neo (simulation), Indiana Jones (research), or Golden Snitch (other). A quest result does not change the official value. To use it, click **Try it in the script**, then **Make these official**.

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
| `records/` | What people saved: sign-offs, comments, flags, quests, old versions. One file for each. |
| `showwork.py` | The math: units, equations, checks, chains. |
| `showwork_page.py` | The layout of a script page. |
| `showwork_quests.py` | The quests page and the trophies. |
| `showwork_marks.py` | The callout types and all the icons. |
| `showwork_avatar.py` | Who claimed which character. |
| `showwork_characters.py` | The 30 character drawings. They are fan art. The characters belong to Nintendo. |
| `archive/` | Old code that the website does not use. |
| `scripts/tutorial/`, `site/tutorial.js` | The practice calculation and its guide. |
| `showwork_site.py` | Home page, map, sweeps, and saves. |
| `index.html`, `site/`, `files.json` | The website. |
| `run.py` | Runs it on your computer. |
| `test_showwork.py` | The tests: `python3 test_showwork.py` |
