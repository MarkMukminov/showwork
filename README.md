# showwork

A team website that shows the math of each calculation script: each step, each equation, and each source.

**Website:** https://markmukminov.github.io/showwork/

**New here?** Take the [tutorial](https://markmukminov.github.io/showwork/#/tutorial). It is a short story in four chapters. You import a practice script about your electric bike and read its answer. Two days later a friend, Sam, says the range looks wrong, and you find out why. Each step lights the part to look at and dims the rest. The guide card has its own column on the right. Each step with a task has a short checklist. An item checks itself off when you do it, for example when you download the script. The guide does not move by itself. When you are ready, click **Next step**. The parts of the page open one by one, and each new part has a green **New** label. The dark around the highlight stays when you scroll away, and an arrow shows which way the highlight is. The guide never opens a part for you. It lights the header, and you click it. A part that opens shows yellow for two seconds, and the page scrolls with a ramp. While the guide leads, the page hides its small print. **Show the whole page** brings it back. Your team never sees what you do there.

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
| Edit words | On a script page, click words that come from the script or its CSV file, such as a title, a name, or a source. **Enter** saves. **Escape** cancels. Edited words have a blue dotted line. |
| Pass a failed check | Open the check and click **Accept anyway**. Your name and reason stay on the page. |
| Set a requirement | Open a script and click **+ Add requirement**. Or open a value and click **Require**. |
| See all checks | The list at the top of a script shows each check. **Checks** shows all scripts. |
| Get a missing value | Click **Quests**. Claim one, get the value, and sign off to earn a trophy. |
| See how scripts connect | Click **Map**. |
| Add a source | Click **Import code**, then **Add a source**. The **Sources** tab lists it. This needs the GitHub key of the Share page. |
| Bring in a Google Sheet | Download it as **.xlsx**, then click **Import code** and **Add the spreadsheet**. The team can view it, download it, or open the Google Sheet. **Turn it into a script** gives you a prompt for an AI, with each cell and formula in it. |
| Take back a sign-off | Open the value and click **Take it back** next to the sign-off. |
| Import a script | Drop the file on the box on the main page. Or click **Import code** and then **Scan it** next to a script in the library. showwork shows each number, source, equation, and check that it finds. |
| Download a script | Open its page. Click **Download script** under the title. |
| Upload a new version | Open the page. Click **Upload a new version**. Pick the file, or edit the code there. |
| Link two scripts | Open a starting value and click **Take this from another script**. Or click **Map**, then **Link two scripts**. |
| Archive or delete a page | Open the page. Click **Archive** or **Delete**. The home page lists both, with **Restore**. |
| See the guesses first | Open **Starting values**. **Judgment calls** come first. **Standard values** stay closed at the bottom. |
| Look at a plot or a table | Open a script and find **Figures**. Drag a 3D plot to turn it. Click **Show the numbers** to see the table. |
| Know if the page is old | Look at **Updated** in the top left. If the site changed after that, click **reload** next to it. |
| Know where you are on a page | Each part of a page is a numbered **station**: 1 Answers, 2 Figures, 3 Experiment, and so on. The map on the left lists them, marks the one you are reading, and jumps to one when you click it. It has three forms. Over 1240 px wide, it shows the full list. From 920 to 1240 px, it shows numbers, and the list opens when you point at it. Under 920 px, a **Parts** tab at the left edge opens the list. |
| Write notes for an AI | Click **Notes** at the right edge. It stays there as you scroll. Type what must change. Click **Copy all for an AI** to copy your notes, the team comments, and the code. |
| Report a bug, or ask for a feature | Click **Report** at the bottom right. Post as yourself or as anonymous. **Bugs & ideas** lists all of them, fixed and not fixed. |
| Read in the dark | Click the moon at the top right for the dark sepia theme. Click the sun for the light one. Until you choose, the site follows your computer. A printed page and a saved PNG stay light. |
| Know what an icon means | Point at it, or tap it. |
| Claim a character | Click **Sign in**. Pick a Mario character, type your name, and click **Claim**. Then click **Save it for my team**, so nobody else takes it. There is no password. |

## How saves work

The website has no server. Your work stays safe on your computer first, and goes to your team when you share it.

1. Every action saves at once on this computer. If you close the tab by mistake, open the website again. Your work is still there. Text that you typed but did not save also comes back. The tutorial has a step to test this.
2. Work that your team does not have yet shows on the yellow **Share** button.
3. Click **Share**. The website opens GitHub with one new file that holds all of your work.
4. Click **Commit changes** on GitHub.
5. About 1 minute later, the website shows your work to everyone. It checks for news every 3 minutes, and when you return to the tab.

The **Notes** pad saves on this computer too. It has one page of notes for each script. It is not shared.

The **Share** page also lets you download your work as one file, and load it on another computer.

### One-click save

Without a key, **Share** opens GitHub and you click **Commit changes** there. With a key, **Share** saves from the website.

1. Open **Share**, then **How to make the key**.
2. Make the key on GitHub. The repository owner uses a fine-grained token for this repository only, with **Contents: Read and write**. A teammate needs a classic token with `public_repo`, which can write to all of that person's public repositories.
3. Paste the key and click **Use this key**.

The key stays in the browser. The scripts of the site run in the same browser, so a bad script could read it. Other websites under the same `github.io` name could read it too. Click **Forget the key** on a computer that other people use.

Only people that you invite to the repository can commit to it. Anyone can read the website. A report can show **Anonymous**, but the GitHub history still shows which account saved the file.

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

## Requirements

A requirement is a limit that a value must keep. For example, "cells across the gap: at least 3".

1. Open a script.
2. Click **+ Add requirement**.
3. Pick the value. It can be a starting value or a calculated value.
4. Pick **at least**, **at most**, **between**, or **equal to**, and type the number and the unit.

The list at the top of the script shows each check with a ✓ or a ✗. The problems come first.
To edit or delete a requirement, click **Edit** or **Delete** on its line in the list.

The checks from the script code have the same two buttons.

- **Edit** changes the limit on the page. The script file does not change, and the line says **edited**.
- If a check compares with an equation, you can change only the allowed difference.
- **Delete** takes the check off the page. To undo it before you share, click **Remove** on the Share page.

- A missed requirement turns its value red. It does not mark later answers as **Do not use**, because the math is still right.
- **Can miss** means that the number passes now, but the uncertain starting values can push it past the limit.
- In test mode, the list uses the test values.
- Like a flag, a requirement stays on your computer until you click **Share**.

## Quests

A quest is a value that the team still needs. Each input with `bounds` is a quest. Anyone can also add one.

1. Click **Claim it**.
2. Get the value by test, simulation, or research.
3. Click **I got it**. Type the value, the proof, and your name.

You get a trophy for the method: MythBuster (test), Neo (simulation), Indiana Jones (research), or Golden Snitch (other). A quest result does not change the official value. To use it, click **Try it in the script**, then **Make these official**.

## Add or change a script

Use **Import code** on the website, or put a `.py` file in a folder inside `scripts/` and push it with git. The website lists it by itself.

**Upload a new version** keeps the page address, links, comments, and place. The website does not edit the file in `scripts/`. It saves the new code as a record, and the page runs that code. **File versions** at the bottom of the page lists each version, to download or to use again. An upload is refused if it drops a value that another page takes. If someone later changes the file with git, the file wins.

There are three ways to bring in code:

| Your code | What to do | AI needed? |
|---|---|---|
| Already uses showwork | Drop the file on **Import code**. | No. |
| You can change it | Open **AI guide**. Copy the first prompt, and give it with your script to an AI. Check the result on the same page, then import it. | One time. |
| You must not change it | Open **AI guide**. Copy the second prompt. The AI writes a template (`name.audit.json`) next to your old script. showwork runs the old code, and compares each number with the template. | One time. |

The checker on the **AI guide** page is not an AI. It reads the script and lists problems with line numbers. You can also run it on your computer:

```bash
python3 lint.py scripts/rde/rde_chamber.py
```

To practice, download `scripts/tutorial/ebike.py` (or use the links on **Import code**) and drop it in the box. A practice import never goes to your team.

Read the AI result yourself, and compare each quote with its source. `scripts/tutorial/old_charger.py` is an example of an old script with a template.

### Sources

A source can have a copy of its file in `sources/`. The **open** link of a value then opens that file in the website, and highlights the quote.

```python
PEGASUS = Source("ARIS PEGASUS report", "The full reference.",
                 file="sources/pegasus_report.pdf")
```

- Copy `quote=` exactly from the file. A match ignores spaces and line breaks. Never write a quote from memory.
- If you did not read the file, leave `quote` empty. The viewer then says that no exact location is recorded.
- Never invent a file path, a source, or a quote. If a file is missing, ask for it.
- A quote from a spreadsheet (.xlsx) is the line of its cell, as the source viewer shows it: `Sheet1!B7: =B5*B6 → 12.3`.
- A web page such as NIST or CODATA stays a `url=`.
- The repo is public, and GitHub refuses a file over 100 MB. Keep only the title page and the cited pages of a PDF. Write their page numbers in `sources/index.json`.
- `python3 scripts/rde/_lint.py` fails if a file is missing or a quote is not in it. It needs `pypdf` or `pdftotext` for a PDF.

### A module that the browser cannot run

The website runs Python in your browser. The browser has `numpy`, `scipy`, `matplotlib`, `pandas`, and `sympy`. It cannot run a module such as `cantera`. Then you run the script on your computer, and import its numbers as a CSV file.

1. Drop the script on **Import code**. The page lists the rows that it needs, and gives a prompt for an AI.
2. Make `script.csv`. This also writes it: `python3 run.py --csv path/to/script.py`
3. Drop `script.py` and `script.csv` together. In `scripts/`, keep them side by side.

```
name,value,unit,source
D,2304.5,m/s,Cantera 3.2.0 on 2026-12-14
My table | Cell (mm),0.41;0.25,,Cantera 3.2.0 on 2026-12-14
```

- The page says which numbers come from the CSV file, and shows the source text.
- A test value does not change these numbers. A number turns red if a value that feeds it changes.
- If the run used a different starting value, give it a row, such as `T1,295,K,note`.

### Numbers from a table

Some numbers come from a published list, such as a drill size. Give the list to the script as a `Table`, and pass `table=` to `sheet.input` or to a `Rule`. A `Rule` is a step where a function picks the number. The page then shows the list, marks the row, and says why the script picked it. The graph boxes say **from a table**.

On the **Map**, an arrow with more than one value shows a count. The names are in a list under the map.

### Which values come first

The page lists **judgment calls** before **standard values**. A value is standard if it has a source and no `bounds`, or if it is a known constant such as gravity. All other values are judgment calls. A failed check or a flag always moves a value to the top. To decide in the script, pass `trivial=True` or `trivial=False` to `sheet.input`. On the website, open the value and click **Move to standard values** or **Move to judgment calls**.

## Figures and tables

A script can add figures. Each figure has a table of its numbers, and a button to download it as CSV.

```python
sheet.plot("Range at each speed", x=v, y=d, over=(10, 35))
sheet.surface("Range from speed and mass", x=v, y=m, z=d, over=((10, 35), (60, 130)))
sheet.path3d("The route", x=east, y=north, z=height)
sheet.table("Common speeds", x=v, y=[P, t, d], at=[12, 16, 20])
```

- If you give a value from a step, showwork traces the equations and draws the figure itself. The page says **from the equations**.
- If you give plain lists, the page says **from the code**.
- A figure from `matplotlib` shows as a picture, with its lines as numbers.
- A sweep of two inputs can show as a 3D surface.
- **All numbers in one table** on each page lists every value, with a CSV download.

## Chain scripts

One script can take a number from another script:

```python
mdot = sheet.use("rde_chamber", "mdot", why="The chamber sets the flow.")
```

If the first script fails a check on that number, the second script shows the failure too. `scripts/rde/test_burn.py` is an example.

You can also make a link on the website, with no code change. Both values must have the same unit, and the website refuses a loop. A page that other pages use cannot be deleted, but you can archive it.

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
- It does not trace loops, solvers, or simulation codes. In an old script, a number from a loop shows as **from the code**. A sweep cannot change it.
- A range comes only from inputs that have `bounds`. It does not include the spread inside an equation, such as 12 ± 5.
- A sweep changes inputs. It does not run the checks again at each point.
- The website runs the scripts in your browser. Invite only people that you trust.

## Files

| File | Contents |
|---|---|
| `scripts/` | Your calculations, in folders. |
| `records/` | What people saved: sign-offs, comments, flags, quests, reports, old versions. One file for each, or one bundle file from **Share**. |
| `showwork.py` | The math: units, equations, checks, chains. |
| `showwork_page.py` | The layout of a script page. |
| `showwork_words.py` | Words that a person edits on the page. |
| `showwork_figures.py` | Plots, 3D plots, and tables. |
| `showwork_legacy.py` | Old scripts that use a template. |
| `showwork_lint.py`, `lint.py` | The script checker. |
| `showwork_workbook.py` | Reads the cells and formulas of an .xlsx file. |
| `showwork_reports.py` | Bugs and feature requests. |
| `showwork_quests.py` | The quests page and the trophies. |
| `showwork_trades.py` | The Trades page: two options side by side. |
| `showwork_marks.py` | The callout types and all the icons. |
| `showwork_avatar.py` | Who claimed which character. |
| `showwork_characters.py` | The 30 character drawings. They are fan art. The characters belong to Nintendo. |
| `archive/` | Old code that the website does not use. |
| `scripts/tutorial/`, `site/tutorial.js` | The practice calculation and its guide. Sam's check sits between two marked lines in `ebike.py`; until the second chapter, the reader gets the script without it. |
| `site/legend.js` | The map of a page's parts, on the left. |
| `showwork_site.py` | Home page, map, sweeps, scan, and saves. |
| `site/store.js` | Keeps your work on your computer, and shares it. |
| `site/manage.js` | Download, new versions, links, archive, delete, and the GitHub key. |
| `site/import.js`, `site/guide.js` | The **Import code** and **AI guide** pages. |
| `site/notes.js`, `showwork_notes.py` | The notepad, and the text that it copies for an AI. |
| `index.html`, `site/`, `files.json` | The website. |
| `run.py` | Runs it on your computer. |
| `test_showwork.py` | The tests: `python3 test_showwork.py` |
