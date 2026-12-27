"""Run:  python3 test_showwork.py"""
import zipfile
import io
import importlib.util
import html
import json
import math
import re
import shutil
import sys
import tempfile
import types
import unittest
from xml.etree import ElementTree
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import showwork
import showwork_trades as trade_list
import showwork_workbook
import showwork_page
import showwork_quests
import showwork_lint
import showwork_avatar  # noqa: E402
import showwork_design  # noqa: E402
import showwork_marks  # noqa: E402
import showwork_page  # noqa: E402
import showwork_site  # noqa: E402
from showwork import Check, Equation, Run, Sheet, Source, parse_unit  # noqa: E402
from showwork_characters import CHARACTERS  # noqa: E402

BOOK = Source("Book", "A book.")
FALL = Equation("v = sqrt(2 * g * h)", "Fall speed", BOOK)
CHAMBER = "rde/rde_chamber"
BURN = "rde/test_burn"


def small_sheet():
    sheet = Sheet("t")
    g = sheet.input("g", 9.81, "m/s^2", "Gravity", why="w")
    h = sheet.input("h", 2000, "mm", "Height", why="w", bounds=(500, 8000))
    return sheet, g, h


class Engine(unittest.TestCase):
    def test_value_and_units(self):
        sheet, g, h = small_sheet()
        v = sheet.step(FALL, "v", "m/s", "Speed", why="w", g=g, h=h)
        self.assertAlmostEqual(v.shown, math.sqrt(2 * 9.81 * 2.0))
        self.assertEqual(v.status, "")

    def test_wrong_unit_is_a_failed_check(self):
        sheet, g, h = small_sheet()
        v = sheet.step(FALL, "v", "kg/mol", "Speed", why="w", g=g, h=h)
        self.assertEqual(v.status, "fail")
        self.assertEqual(v.checks[0].label, "Units do not match")

    def test_cannot_add_different_units(self):
        sheet, g, h = small_sheet()
        bad = Equation("x = g + h", "bad", BOOK)
        with self.assertRaisesRegex(ValueError, "Cannot add"):
            sheet.step(bad, "x", "m", "x", why="w", g=g, h=h)

    def test_bare_number_is_refused(self):
        sheet, g, _ = small_sheet()
        with self.assertRaisesRegex(TypeError, "no source"):
            sheet.step(FALL, "v", "m/s", "Speed", why="w", g=g, h=2.0)

    def test_math_outside_an_equation_is_refused(self):
        _, g, h = small_sheet()
        with self.assertRaisesRegex(TypeError, "in an Equation"):
            g * h

    def test_code_in_an_equation_is_refused(self):
        with self.assertRaises(ValueError):
            Equation("x = __import__('os')", "bad", BOOK)

    def test_one_symbol_for_one_value(self):
        sheet, _, _ = small_sheet()
        with self.assertRaisesRegex(ValueError, "Two values"):
            sheet.input("g", 1, "m", "again", why="w")

    def test_failure_reaches_later_steps(self):
        sheet, g, h = small_sheet()
        v = sheet.step(FALL, "v", "m/s", "Speed", why="w", g=g, h=h)
        sheet.check(v, "c", expect=100, unit="m/s", within=0.1, source=BOOK)
        twice = Equation("u = 2 * v", "Twice", BOOK)
        u = sheet.step(twice, "u", "m/s", "Double", why="w", v=v)
        self.assertEqual(u.failed_upstream, [v])

    def test_range(self):
        sheet, g, h = small_sheet()
        v = sheet.step(FALL, "v", "m/s", "Speed", why="w", g=g, h=h)
        low, high = sheet.spread(v)
        self.assertAlmostEqual(low, math.sqrt(2 * 9.81 * 0.5))
        self.assertAlmostEqual(high, math.sqrt(2 * 9.81 * 8.0))
        self.assertAlmostEqual(v.shown, math.sqrt(2 * 9.81 * 2.0))

    def test_text_cannot_inject_html(self):
        sheet = Sheet("<script>alert(1)</script>")
        self.assertNotIn("<script>alert",
                         showwork_page.render(sheet, "x.py"))

    def test_units_parse(self):
        self.assertEqual(parse_unit("J/(mol*K)")[1], (1, 2, -2, -1, -1))
        self.assertEqual(parse_unit("kg/m^3")[1], (1, -3, 0, 0, 0))


class Chamber(unittest.TestCase):
    """Compare the RDE script with the same math done a second way."""

    @classmethod
    def setUpClass(cls):
        cls.sheet = Run(HERE).load(CHAMBER)

    def test_numbers(self):
        # These are the numbers of the script, typed again by hand.
        grams = 2.016 + 0.5 * 31.998 + 1.88 * 28.014
        molar = grams / 3.38 / 1000
        gas = 8.314462618 / molar
        heat = 241830 / (grams / 1000)
        speed = math.sqrt(2 * 0.96 * heat)
        cell = self.sheet.value("lam").si
        height = 12 * cell
        gap = 0.2 * height
        density = 101325 / (gas * 298.15)
        expected = {
            "a_0": math.sqrt(1.4 * gas * 298.15),
            "D_CJ": speed,
            "h": height * 1000,
            "Delta": gap * 1000,
            "L": 2 * height * 1000,
            "d_c": 7 * height / math.pi * 1000,
            # With one wave, the diameter cancels out of the mass flow.
            "mdot": density * gap * height * speed,
        }
        for name, value in expected.items():
            self.assertAlmostEqual(self.sheet.value(name).shown / value, 1, 6,
                                   name)

    def test_the_wave_speed_check_fails_and_spreads(self):
        self.assertEqual(self.sheet.value("D_CJ").status, "fail")
        self.assertTrue(self.sheet.value("mdot").failed_upstream)
        self.assertFalse(self.sheet.value("d_c").failed_upstream)

    def test_all_units_agree(self):
        labels = [c.label for v in self.sheet.steps for c in v.checks]
        self.assertNotIn("Units do not match", labels)


class Chain(unittest.TestCase):
    def test_number_moves_to_the_next_script(self):
        run = Run(HERE)
        burn = run.load(BURN)
        flow = run.load(CHAMBER).value("mdot")
        self.assertIs(burn.value("mdot").link, flow)
        self.assertAlmostEqual(burn.value("m_burn").shown, flow.shown)

    def test_failure_and_range_follow_the_chain(self):
        run = Run(HERE)
        burn = run.load(BURN)
        total = burn.value("m_burn")
        self.assertTrue(total.failed_upstream)
        theirs = run.load(CHAMBER)
        for mine, other in zip(burn.spread(total),
                               theirs.spread(theirs.value("mdot"))):
            self.assertAlmostEqual(mine, other)

    def test_test_value_in_the_first_script_moves_the_second(self):
        official = Run(HERE).load(BURN).value("m_burn").shown
        hot = Run(HERE, {CHAMBER: {"T_0": 350}}).load(BURN).value("m_burn")
        # Mass flow goes as gas density, which goes as 1 / temperature.
        self.assertAlmostEqual(hot.shown / official, 298.15 / 350)
        self.assertTrue(hot.in_test)


class Folder(unittest.TestCase):
    """Each test gets its own copy of the scripts, with no records."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        shutil.copytree(HERE / "scripts", self.root / "scripts",
                        ignore=shutil.ignore_patterns("__pycache__",
                                                      "rde_sizing.py", "rde_holes.py",
                                                      "rde_cell_size.*"))
        before = showwork_site.ROOT
        showwork_site.ROOT = self.root
        self.addCleanup(setattr, showwork_site, "ROOT", before)

    def save(self, kind, fields, trial=None, script=CHAMBER):
        """What a person does: take the file and commit it."""
        file = json.loads(showwork_site.new_record(
            kind, script, json.dumps(fields), json.dumps(trial or {})))
        path = self.root / file["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(file["content"])
        return file["record"]

    def load(self, script=CHAMBER):
        return Run(self.root).load(script)

    def edit(self, old, new):
        path = self.root / "scripts" / f"{CHAMBER}.py"
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))

    def valid(self, symbol):
        sheet = self.load()
        return [r["name"] for r, ok in sheet.signoffs(sheet.value(symbol)) if ok]


class Reasons(Folder):
    def test_the_page_can_reword_a_reason(self):
        original = self.load().value("lam").why
        self.save("reason", {"item": "lam", "text": "A better reason.",
                             "name": "Ana"})
        v = self.load().value("lam")
        self.assertEqual(v.why, "A better reason.")
        self.assertEqual(v.reworded["name"], "Ana")
        self.save("reason", {"item": "lam", "text": "  "})
        self.assertEqual(self.load().value("lam").why, original)


class Tables(unittest.TestCase):
    def sheet(self, number=2, value=1):
        from showwork import Rule, Sheet, Source, Table

        sheet = Sheet("t")
        src = Source("Book", "A book.")
        sizes = Table("Sizes", ["Name", "Size (mm)"],
                      [[f"#{n}", float(n)] for n in range(1, 21)],
                      key="Size (mm)", source=src)
        x = sheet.input("x", value, "-", "X", why="test")
        d = sheet.step(Rule("d", ["x"], lambda x: 12 * x, "mm", "Smallest that fits", src,
                            assumes=["It must fit"], table=sizes),
                       "d", "mm", "Size", why="test", x=x)
        y = sheet.input("y", number, "mm", "Y", why="test", table=sizes)
        sheet.results(d)
        return sheet, d, y

    def test_a_picked_value_shows_its_table_and_its_row(self):
        sheet, d, y = self.sheet()
        html = showwork_page.step_row(d, sheet, "s.py", True)
        self.assertIn("Picked from a table", html)
        self.assertIn('<tr class="picked"><td>#12</td><td>12</td></tr>', html)
        self.assertIn("Why this row:", html)
        self.assertIn("Show all 20 rows", html)
        self.assertNotIn("choose(", html.split("<details class=\"inner\"><summary>Full citation")[0])

    def test_a_starting_value_shows_its_table(self):
        sheet, d, y = self.sheet()
        self.assertEqual(showwork_page.origin(y), "from a table")
        self.assertIn('<tr class="picked"><td>#2</td>', showwork_page.input_row(y, sheet, "s.py", True))

    def test_the_graph_box_says_table(self):
        sheet, d, y = self.sheet()
        self.assertIn("from a table", showwork_page.trace(d))
        self.assertIn("from a table", showwork_page.result_card(d, sheet, True, None))

    def test_a_number_that_is_not_in_its_table_is_refused(self):
        with self.assertRaisesRegex(ValueError, "not in the table"):
            self.sheet(number=2.5)


class MapWords(Folder):
    def test_many_values_show_a_count_and_a_list_under_the_map(self):
        folder = self.root / "scripts" / "t"
        folder.mkdir()
        (folder / "a.py").write_text(
            'from showwork import Sheet\ns = Sheet("Same name")\n'
            'x = s.input("x", 1, "m", "First thing", why="t")\n'
            'y = s.input("y", 2, "m", "Second thing", why="t")\ns.show()\n')
        (folder / "b.py").write_text(
            'from showwork import Sheet\ns = Sheet("Same name")\n'
            's.use("a", "x", why="t")\ns.use("a", "y", why="t")\ns.show()\n')
        html = showwork_site.chain_map()
        self.assertIn(">2 values</div>", html)
        self.assertIn("What moves along the arrows", html)
        self.assertIn("<small>t/a</small>", html)  # two pages with one title
        self.assertIn("Import code", showwork_site.home())


class Rules(unittest.TestCase):
    def test_a_picked_value_moves_when_an_input_changes(self):
        from showwork import Equation, Rule, Sheet, Source

        def choose(x):
            return 1.0 if x < 5 else 2.0

        sheet = Sheet("t")
        src = Source("s", "s")
        x = sheet.input("x", 1, "-", "X", why="test")
        y = sheet.step(Rule("y", ["x"], choose, "-", "Pick", src,
                            tag=lambda n: f"size {n:g}"),
                       "y", "-", "Y", why="test", x=x)
        self.assertEqual(y.text, "1 (size 1)")
        self.assertTrue(sheet.movable(y))
        self.assertEqual(sheet.recompute({x: 9})(y), 2.0)


def small_workbook():
    """The bytes of an .xlsx file with two sheets, a formula and a copied formula."""
    main = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    parts = {
        "xl/workbook.xml": f'<workbook {main} xmlns:r="{rel}"><sheets><sheet name="Flow" r:id="a"/>'
                           '<sheet name="My notes" r:id="b"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<Relationships xmlns="x"><Relationship Id="a" '
                                      'Target="worksheets/sheet1.xml"/><Relationship Id="b" '
                                      'Target="/xl/worksheets/sheet2.xml"/></Relationships>',
        "xl/sharedStrings.xml": f"<sst {main}><si><t>Mass flow</t></si>"
                                "<si><r><t>Two </t></r><r><t>parts</t></r></si></sst>",
        "xl/worksheets/sheet1.xml": f'<worksheet {main}><sheetData><row><c r="A1" t="s"><v>0</v></c>'
                                    '<c r="B1"><v>0.5</v></c><c r="C1"/></row><row>'
                                    '<c r="B2"><f t="shared" si="0" ref="B2:B3">B1*2</f><v>1</v></c>'
                                    '<c r="B3"><f t="shared" si="0"/><v>2</v></c></row></sheetData></worksheet>',
        "xl/worksheets/sheet2.xml": f'<worksheet {main}><sheetData><row><c r="A1" t="s"><v>1</v></c>'
                                    '<c r="B1" t="b"><v>1</v></c></row></sheetData></worksheet>',
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as book:
        for name, words in parts.items():
            book.writestr(name, words)
    return out.getvalue()


class Workbooks(unittest.TestCase):
    def test_each_cell_is_one_line(self):
        self.assertEqual(showwork_workbook.text(small_workbook()).splitlines(), [
            "=== Flow ===", "Flow!A1: Mass flow", "Flow!B1: 0.5", "Flow!B2: =B1*2 → 1",
            "Flow!B3: (the formula of B2, copied here: =B1*2) → 2", "",
            "=== My notes ===", "'My notes'!A1: Two parts", "'My notes'!B1: TRUE"])

    def test_a_file_that_is_not_a_workbook(self):
        with self.assertRaisesRegex(ValueError, "not an Excel file"):
            showwork_workbook.text(b"name,value")

    def test_the_linter_finds_a_quote_in_a_cell(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "sources").mkdir()
            (root / "scripts").mkdir()
            (root / "sources" / "flow.xlsx").write_bytes(small_workbook())
            (root / "scripts" / "a.py").write_text(
                'S = Source("a", "a", file="sources/flow.xlsx")\n'
                'x = sheet.input("x", 1, "m", "X", source=S, quote="Flow!B2: =B1*2 → 1")\n'
                'y = sheet.input("y", 1, "m", "Y", source=S, quote="Flow!B2: =B1*3 → 1")\n',
                encoding="utf-8")
            errors = showwork_lint.check_sources(root)
        self.assertEqual(len(errors), 1)
        self.assertIn("B1*3", errors[0])


class SignOffs(Folder):
    def test_a_signoff_needs_a_name(self):
        with self.assertRaisesRegex(ValueError, "name"):
            self.save("signoff", {"item": "T_0", "name": "  "})

    def test_signoff_shows(self):
        self.save("signoff", {"item": "T_0", "name": "Ana"})
        self.assertEqual(self.valid("T_0"), ["Ana"])
        self.assertIn("Ana", showwork_site.script(CHAMBER))
        self.assertIn("1 of 32 signed off", showwork_site.home())

    def test_signoff_expires_when_the_number_changes(self):
        self.save("signoff", {"item": "T_0", "name": "Ana"})
        self.save("signoff", {"item": "a_0", "name": "Ana"})
        self.edit('"T_0", 298.15', '"T_0", 310')
        self.assertEqual(self.valid("T_0"), [])
        self.assertEqual(self.valid("a_0"), [])  # it depends on T_0
        self.assertIn("Expired", showwork_site.script(CHAMBER))

    def test_signoff_expires_when_the_equation_changes(self):
        self.save("signoff", {"item": "h", "name": "Ana"})
        self.edit('"h = 12 * lam"', '"h = 13 * lam"')
        self.assertEqual(self.valid("h"), [])

    def test_a_signoff_can_be_taken_back(self):
        self.save("signoff", {"item": "T_0", "name": "Ana"})
        self.save("signoff", {"item": "T_0", "name": "Ben"})
        sheet = self.load()
        ana = next(r for r, _ in sheet.signoffs(sheet.value("T_0")) if r["name"] == "Ana")
        self.assertIn('data-what="signoff"', showwork_site.script(CHAMBER))
        with self.assertRaisesRegex(ValueError, "name"):
            self.save("close", {"target": ana["id"], "name": ""})
        self.save("close", {"target": ana["id"], "name": "Ana"})
        self.assertEqual(self.valid("T_0"), ["Ben"])
        self.save("signoff", {"item": "T_0", "name": "Ana"})  # and signed again
        self.assertEqual(sorted(self.valid("T_0")), ["Ana", "Ben"])

    def test_no_signoff_in_test_mode(self):
        self.save("signoff", {"item": "T_0", "name": "Ana"})
        page = showwork_site.script(
            CHAMBER, json.dumps({CHAMBER: {"T_0": 350}}))
        self.assertIn("No sign-off or flag in test mode", page)
        self.assertNotIn('class="tag signed">✓ Ana</em></span>\n    '
                         '<span class="mid from-where ours">', page)


class Versions(Folder):
    TRIAL = {CHAMBER: {"T_0": 350}}

    def test_test_values_do_not_change_the_official_ones(self):
        showwork_site.script(CHAMBER, json.dumps(self.TRIAL))
        self.assertEqual(self.load().value("T_0").given, 298.15)

    def test_new_version_replaces_values_and_clears_signoffs(self):
        self.save("signoff", {"item": "T_0", "name": "Ana"})
        self.save("signoff", {"item": "d_c", "name": "Ben"})
        old_speed = self.load().value("a_0").text
        record = self.save("version", {"name": "Cy"}, self.TRIAL)

        sheet = self.load()
        self.assertEqual(sheet.value("T_0").given, 350)
        self.assertEqual(sheet.version_number, 2)
        self.assertNotEqual(sheet.value("a_0").text, old_speed)
        for v in sheet.values:  # nothing is signed, even unchanged values
            self.assertEqual(sheet.signoffs(v), [])
        # The archive keeps a simple list of what was signed.
        self.assertEqual(
            sorted((who, what) for who, what, *_ in
                   record["archive"]["signoffs"]),
            [("Ana", "Fresh gas temperature"), ("Ben", "Minimum diameter")])
        page = showwork_site.script(CHAMBER)
        self.assertIn("Past versions", page)
        self.assertIn("<b>Ben</b> signed off on Minimum diameter", page)

    def test_new_version_needs_no_signoff(self):
        record = self.save("version", {}, self.TRIAL)
        self.assertEqual(record["archive"]["signoffs"], [])
        self.assertEqual(self.load().value("T_0").given, 350)

    def test_a_later_signoff_counts_in_the_new_version(self):
        self.save("version", {}, self.TRIAL)
        self.save("signoff", {"item": "T_0", "name": "Ana"})
        self.assertEqual(self.valid("T_0"), ["Ana"])

    def test_nothing_changed_is_refused(self):
        with self.assertRaisesRegex(ValueError, "did not change"):
            self.save("version", {})

    def test_the_next_script_uses_the_new_value(self):
        before = self.load(BURN).value("m_burn").shown
        self.save("version", {}, self.TRIAL)
        after = self.load(BURN).value("m_burn").shown
        self.assertAlmostEqual(after / before, 298.15 / 350)

    def test_a_later_edit_of_the_script_wins(self):
        self.save("version", {}, self.TRIAL)
        self.edit('"T_0", 298.15', '"T_0", 310')
        self.assertEqual(self.load().value("T_0").given, 310)


class Website(Folder):
    def test_comment_shows_and_cannot_inject_html(self):
        self.save("comment", {"name": "Ana", "item": "T_0",
                              "text": "<img src=x onerror=alert(1)>"})
        self.save("comment", {"name": "Ben", "item": "", "text": "Whole script"})
        page = showwork_site.script(CHAMBER)
        self.assertIn("&lt;img src=x", page)
        self.assertNotIn("<img src=x", page)
        self.assertIn("Whole script", page)

    def test_a_broken_script_does_not_stop_the_others(self):
        (self.root / "scripts/rde/broken.py").write_text("1 / 0\n")
        home = showwork_site.home()
        self.assertIn("did not run", home)
        self.assertIn("Combustion chamber sizing", home)
        self.assertIn("ZeroDivisionError", showwork_site.chain_map())

    def test_a_loop_between_scripts_is_refused(self):
        for a, b in (("one", "two"), ("two", "one")):
            (self.root / f"scripts/{a}.py").write_text(
                "from showwork import Sheet\n"
                f"s = Sheet('{a}')\ns.use('{b}', 'x', why='w')\n")
        with self.assertRaisesRegex(ValueError, "in a loop"):
            self.load("one")

    def test_diagram(self):
        short, full = showwork_site.diagram(), showwork_site.diagram(True)
        self.assertIn('class="band"', short)
        self.assertLessEqual(short.count('class="dbox '), full.count('class="dbox '))
        ids = set(re.findall(r'data-id="(d\d+)"', full))
        ends = re.findall(r'data-[ab]="(d\d+)"', full)
        self.assertTrue(ends)
        self.assertLessEqual(set(ends), ids)  # each arrow joins two boxes

    def test_sweep_points(self):
        sheet = showwork_site.load(BURN)
        v, out = sheet.all_inputs()[0], [s for s in sheet.steps if s.equation][-1]
        ask = {"output": out.symbol, "ranges": [{"ref": v.ref, "low": 1, "high": 2}]}
        def count(**more):
            found = showwork_site.sweep(BURN, "{}", json.dumps(dict(ask, **more)))
            return len(json.loads(found)["charts"][0]["x"])
        self.assertEqual(count(), 41)
        self.assertEqual(count(points=301), 301)
        for bad in (1, 2.5, 5000):
            with self.assertRaisesRegex(ValueError, "Points"):
                count(points=bad)

    def test_sweep(self):
        ask = {"output": "m_burn",
               "ranges": [{"ref": f"{BURN}:t_burn", "low": 1, "high": 3}]}
        found = json.loads(showwork_site.sweep(BURN, "{}", json.dumps(ask)))
        line = found["charts"][0]["series"][0]["y"]
        self.assertAlmostEqual(line[-1] / line[0], 3)
        self.assertTrue(found["bad"])

    def test_sweep_of_two_inputs_in_an_earlier_script(self):
        ask = {"output": "m_burn", "shape": "together", "ranges": [
            {"ref": f"{CHAMBER}:T_0", "low": 250, "high": 350},
            {"ref": f"{CHAMBER}:p_0", "low": 100, "high": 400}]}
        found = json.loads(showwork_site.sweep(BURN, "{}", json.dumps(ask)))
        lines = [s["y"] for s in found["charts"][0]["series"]]
        self.assertEqual(len(lines), 4)
        # Mass flow goes as pressure, so the top line is 4 times the bottom one.
        self.assertAlmostEqual(lines[-1][0] / lines[0][0], 4)

    def test_sweep_as_a_surface(self):
        ask = {"output": "m_burn", "shape": "surface", "ranges": [
            {"ref": f"{CHAMBER}:T_0", "low": 250, "high": 350},
            {"ref": f"{CHAMBER}:p_0", "low": 100, "high": 400}]}
        found = json.loads(showwork_site.sweep(BURN, "{}", json.dumps(ask)))
        surface = found["charts"][0]
        self.assertEqual(surface["kind"], "surface")
        self.assertEqual(len(surface["z"]), len(surface["y"]))
        self.assertEqual(len(surface["z"][0]), len(surface["x"]))
        # One row has one pressure, one column has one temperature.
        self.assertAlmostEqual(surface["z"][-1][0] / surface["z"][0][0], 4)

    def test_sweep_refuses_a_backward_range(self):
        ask = {"output": "m_burn",
               "ranges": [{"ref": f"{BURN}:t_burn", "low": 3, "high": 1}]}
        with self.assertRaisesRegex(ValueError, "below"):
            showwork_site.sweep(BURN, "{}", json.dumps(ask))


CHECK = "Wave speed vs. NASA CEA"


class FlagsAndAccepts(Folder):
    def accept(self):
        return self.save("accept", {"item": "D_CJ", "check": CHECK,
                                    "name": "Ana", "reason": "Rough sizing only"})

    def test_accept_passes_the_check_and_keeps_it_visible(self):
        self.assertTrue(self.load().value("mdot").failed_upstream)
        self.accept()
        sheet = self.load()
        self.assertEqual(sheet.value("D_CJ").status, "accepted")
        self.assertFalse(sheet.value("mdot").failed_upstream)
        self.assertTrue(sheet.value("mdot").leans_on_accept)
        page = showwork_site.script(CHAMBER)
        self.assertIn("accepted this on", page)
        self.assertIn("Rough sizing only", page)
        self.assertIn("30% higher", page)  # the real result stays
        self.assertIn("rests on an accepted check", page)
        # The other warning stays, but nothing says "failed" now.
        self.assertNotIn("check failed", showwork_site.home())

    def test_accept_follows_the_chain(self):
        self.accept()
        burn = self.load(BURN)
        self.assertFalse(burn.value("m_burn").failed_upstream)
        self.assertTrue(burn.value("m_burn").leans_on_accept)

    def test_accept_needs_a_name_and_a_reason(self):
        for fields, word in (({"reason": "x"}, "name"), ({"name": "Ana"}, "why")):
            with self.assertRaisesRegex(ValueError, word):
                self.save("accept", {"item": "D_CJ", "check": CHECK, **fields})

    def test_accept_stays_when_an_unrelated_number_changes(self):
        self.accept()
        self.edit('"T_0", 298.15', '"T_0", 310')  # wave speed does not use it
        self.assertEqual(self.load().value("D_CJ").status, "accepted")

    def test_accept_expires_when_a_number_changes(self):
        self.accept()
        self.edit('"gamma", 1.4', '"gamma", 1.35')
        sheet = self.load()
        self.assertEqual(sheet.value("D_CJ").status, "fail")
        self.assertIn("accepted this before", showwork_site.script(CHAMBER))

    def test_a_new_version_clears_accepts_and_archives_them(self):
        self.accept()
        record = self.save("version", {}, {CHAMBER: {"lam": 9}})
        self.assertEqual(self.load().value("D_CJ").status, "fail")
        self.assertEqual(record["archive"]["accepted"][0][0], "Ana")
        self.assertIn("Checks accepted by hand", showwork_site.script(CHAMBER))

    def test_undo_an_accept(self):
        record = self.accept()
        self.save("close", {"target": record["id"], "name": "Ben"})
        self.assertEqual(self.load().value("D_CJ").status, "fail")

    def test_a_flag_marks_a_good_value_and_what_comes_after(self):
        self.assertFalse(self.load().value("a_0").failed_upstream)
        flag = self.save("flag", {"item": "T_0", "level": "fail",
                                  "name": "Ben", "text": "Wrong room"})
        sheet = self.load()
        self.assertEqual(sheet.value("T_0").status, "fail")
        self.assertTrue(sheet.value("a_0").failed_upstream)
        self.assertTrue(self.load(BURN).value("m_burn").failed_upstream)
        self.assertIn("Houston, we have a problem", showwork_site.script(CHAMBER))
        self.save("close", {"target": flag["id"], "name": "Ben"})
        self.assertFalse(self.load().value("a_0").failed_upstream)

    def test_a_flag_needs_a_level_a_name_and_words(self):
        good = {"item": "T_0", "level": "warn", "name": "Ben", "text": "Hmm"}
        for key in ("level", "name", "text"):
            with self.assertRaises(ValueError):
                self.save("flag", {**good, key: ""})


class Callouts(Folder):
    def test_a_callout_shows_at_the_top_until_done(self):
        record = self.save("comment", {"item": "T_0", "kind": "sus",
                                       "name": "Ana", "text": ""})
        self.assertIn('class="chip"', showwork_site.script(CHAMBER))
        self.save("close", {"target": record["id"], "name": "Ben"})
        page = showwork_site.script(CHAMBER)
        self.assertNotIn('class="chip"', page)
        self.assertIn("done by Ben", page)

    def test_a_plain_comment_needs_words(self):
        with self.assertRaisesRegex(ValueError, "Write"):
            self.save("comment", {"item": "T_0", "name": "Ana", "text": " "})

    def test_a_prediction_says_if_it_was_right(self):
        speed = self.load().value("a_0").shown
        for low, high in ((speed - 1, speed + 1), (speed * 2, "")):
            self.save("comment", {"item": "a_0", "kind": "expect",
                                  "name": "Ana", "low": low, "high": high})
        page = showwork_site.script(CHAMBER)
        self.assertIn("Called it.", page)
        self.assertIn("Plot twist", page)

    def test_a_prediction_needs_a_number(self):
        for low, high, word in (("", "", "expect"), ("5", "2", "larger"),
                                ("many", "", "not a number")):
            with self.assertRaisesRegex(ValueError, word):
                self.save("comment", {"item": "a_0", "kind": "expect",
                                      "name": "Ana", "low": low, "high": high})


class CheckTable(unittest.TestCase):
    def test_checks_that_subjects_share_stand_in_a_table(self):
        import showwork_page as pg
        entries = [("304: melts", 1), ("316: melts", 2), ("304: fatigue", 3),
                   ("316: fatigue", 4), ("Plate is thick", 5), ("Pipe: rated", 6)]
        (subjects, whats, cells), = pg.same_kind(entries)
        self.assertEqual(subjects, ["304", "316"])
        self.assertEqual(whats, ["melts", "fatigue"])
        self.assertEqual(cells[("316", "melts")], 2)
        self.assertEqual(pg.same_kind([("304: melts", 1), ("316: melts", 2)]), [])

    def test_the_thermal_page_shows_the_table(self):
        page = showwork_site.script("rde/rde_thermal")
        self.assertIn('<table class="ctable">', page)
        self.assertIn("<th>Copper C101</th>", page)


class DiagramKey(unittest.TestCase):
    def test_the_key_filters_and_team_choices_have_their_own_kinds(self):
        page = showwork_site.diagram()
        for pick in (".dbox.choice:not(.backed)", ".dbox.choice.backed", ".dbox.has-quest", ".dbox:has(.dtick)"):
            self.assertIn(f'data-dkey="{pick}"', page)
        self.assertRegex(page, r'class="dbox choice backed[^"]* marked')
        self.assertIn('<i class="dtick">✓</i>', page)
        # a choice with no source and no sign-off has no check mark
        for box in re.findall(r'<div class="dbox choice(?! backed)[^"]*".*?</div>', page, re.S):
            if "Signed off by" not in box:
                self.assertNotIn("dtick", box)


class DiagramSigners(Folder):
    def test_a_sign_off_puts_a_tick_and_a_face_on_the_box(self):
        before = showwork_site.diagram()
        self.assertNotIn("Signed off by", before)
        v = next(v for v in showwork_site.load(CHAMBER).inputs if not v.source and not v.link)
        self.save("signoff", {"item": v.symbol, "name": "Ana"})
        box = next(b for b in re.findall(r'<div class="dbox choice[^"]*".*?</div>', showwork_site.diagram(), re.S)
                   if "Signed off by: Ana" in b)
        self.assertIn('<i class="dtick">✓</i>', box)
        self.assertRegex(box, r'<span class="dfaces"><svg class="face')


class OldFiles(unittest.TestCase):
    def test_an_old_stylesheet_also_makes_the_page_reload(self):
        js = (HERE / "site" / "app.js").read_text()
        body = js[js.index("async function oldCode()"):js.index("async function boot()")]
        self.assertIn('link[href^="site/"]', body)


class TradeOrder(unittest.TestCase):
    def test_unfinished_trades_come_first_and_the_page_has_a_search(self):
        def one(key, winner):
            return {"type": "trade", "id": key, "at": key, "script": "", "title": key, "name": "Ana",
                    "options": ["a", "b"], "rows": [], "winner": winner, "date": "2026-12-01"}
        records = [one("20261201-000000-done", 0), one("20261101-000000-open", None)]
        page = trade_list.view(records, {})
        self.assertLess(page.index("Not finished (1)"), page.index("20261101-000000-open</h3>"))
        self.assertLess(page.index("20261101-000000-open</h3>"), page.index("Finished (1)"))
        self.assertLess(page.index("Finished (1)"), page.index("20261201-000000-done</h3>"))
        self.assertIn("data-tsearch", page)


class DropAndComment(Folder):
    def quest(self):
        sheet = showwork_site.load(CHAMBER)
        return next(q for q in showwork_quests.quests(sheet.records, sheet) if q["key"].startswith("range:"))

    def test_a_dropped_quest_and_a_marked_value_leave_the_open_list(self):
        q = self.quest()
        self.save("tag", {"quest": q["key"], "tag": "dropped", "name": "Ana", "text": "not needed"})
        page = showwork_site.quests()
        self.assertIn("Dropped (1)", page)
        self.assertNotIn(f'data-quest="{q["key"]}" data-script="{CHAMBER}"', page)
        self.save("tag", {"quest": q["key"], "tag": "", "name": "Ana"})
        self.assertNotIn("Dropped (", showwork_site.quests())
        self.save("tag", {"item": q["item"], "tag": "fudge", "name": "Ana"})
        self.assertEqual(showwork_site.load(CHAMBER).value(q["item"]).tag, "fudge")
        self.assertIn("marked as fudge factor by Ana", showwork_site.quests())
        self.assertIn('class="dbox fudge', showwork_site.diagram())
        with self.assertRaisesRegex(ValueError, "Type your name"):
            self.save("tag", {"item": q["item"], "tag": "", "name": ""})

    def test_a_comment_stays_on_a_finished_quest(self):
        q = self.quest()
        self.save("qnote", {"quest": q["key"], "text": "first note", "name": "Ana"})
        self.save("claim", {"quest": q["key"], "name": "Ana"})
        self.save("found", {"quest": q["key"], "got": "2", "how": "test", "text": "measured", "name": "Ana"})
        self.save("qnote", {"quest": q["key"], "text": "note after", "name": "Ben"})
        page = showwork_site.quests()
        done = page[page.index("<h2>Done</h2>"):]
        self.assertIn("first note", done)
        self.assertIn("note after", done)
        self.assertIn("data-comment-done", done)


class DiagramEdit(Folder):
    def test_each_box_says_what_it_stands_for(self):
        page = showwork_site.diagram()
        self.assertIn("data-dedit", page)
        members = [json.loads(html.unescape(x)) for x in re.findall(r'data-edit="([^"]*)"', page)]
        self.assertTrue(members)
        for group in members:
            for m in group:
                self.assertEqual(showwork_site.load(m["script"]).value(m["item"]).label, m["label"])

    def test_a_change_from_the_diagram_replaces_the_official_value(self):
        v = next(v for v in showwork_site.load(CHAMBER).inputs
                 if not v.link and isinstance(v.given, (int, float)) and v.given)
        number = v.given * 2
        self.save("version", {"name": "Ana", "reason": "new test"}, trial={CHAMBER: {v.symbol: number}})
        self.assertEqual(showwork_site.load(CHAMBER).value(v.symbol).given, number)


class NotVerified(unittest.TestCase):
    def test_a_not_verified_value_keeps_its_kind_and_turns_yellow(self):
        page = showwork_site.diagram()
        self.assertNotIn("<small>Not verified", page)
        self.assertRegex(page, r'class="dbox choice unverified')


class HidePassedChecks(unittest.TestCase):
    def test_met_checks_go_and_warned_or_failed_checks_stay(self):
        def checks(page):
            found = re.findall(r'<div class="dbox (rule[^"]*)"[^>]*data-tip="([^"]*)"', page)
            met = {tip for kind, tip in found if not ({"warn", "fail"} & set(kind.split()))}
            other = {tip for kind, tip in found if {"warn", "fail"} & set(kind.split())}
            return met, other
        met, other = checks(showwork_site.diagram(True))
        self.assertTrue(met and other)
        hidden_met, hidden_other = checks(showwork_site.diagram(True, hide_passed=True))
        self.assertFalse(hidden_met)
        self.assertEqual(hidden_other, other)


class Drafts(unittest.TestCase):
    def test_a_saved_draft_does_not_set_a_file_box(self):
        # A browser throws when a script sets a file box. The dialog then never opens.
        js = (HERE / "site" / "store.js").read_text()
        body = js[js.index("function keepDraft("):js.index("function dropDraft(")]
        self.assertIn("el.type === 'file'", body)


class Quests(Folder):
    QUEST = {"quest": "range:lam", "name": "Ana"}

    def turn_in(self, **changes):
        fields = {**self.QUEST, "got": "8.5", "how": "test",
                  "text": "Soot foil, run 3", **changes}
        return self.save("found", fields)

    def test_an_unsure_input_is_a_quest(self):
        page = showwork_site.quests()
        self.assertIn("Detonation cell size", page)
        self.assertIn("Wave spacing ratio", page)
        self.assertIn("2 open", page)

    def test_claim_then_sign_off_earns_a_trophy(self):
        self.save("claim", self.QUEST)
        self.assertIn("<b>Ana</b> claimed this", showwork_site.quests())
        record = self.turn_in()
        self.assertEqual(record["got"], "8.5 mm")
        page = showwork_site.quests()
        self.assertIn("1 open", page)
        self.assertIn("MythBuster trophy", page)
        self.assertIn("Padawan", page)
        self.assertIn('data-try="8.5"', page)
        self.assertIn("MythBuster trophy", showwork_site.script(CHAMBER))
        # A quest result does not change the official value.
        self.assertEqual(self.load().value("lam").given, 10)

    def test_no_trophy_without_a_claim(self):
        with self.assertRaisesRegex(ValueError, "Claim it first"):
            self.turn_in()

    def test_a_trophy_needs_a_value_proof_and_a_name(self):
        self.save("claim", self.QUEST)
        for key in ("got", "text", "name"):
            with self.assertRaises(ValueError):
                self.turn_in(**{key: ""})
        with self.assertRaisesRegex(ValueError, "not a number"):
            self.turn_in(got="about nine")

    def test_reopen_takes_the_trophy_back(self):
        self.save("claim", self.QUEST)
        record = self.turn_in()
        self.save("close", {"target": record["id"], "name": "Ben"})
        page = showwork_site.quests()
        self.assertIn("2 open", page)
        self.assertNotIn("MythBuster trophy", page)

    def test_a_result_links_to_the_exact_place_in_a_file(self):
        self.save("claim", self.QUEST)
        self.turn_in(file="ebnoether_thesis.pdf", page="10", quote="cell width <b>",
                     src="Ebnöther table 2")
        page = showwork_site.quests()
        self.assertIn('href="#/source/ebnoether_thesis.pdf?q=cell%20width%20%3Cb%3E&amp;page=10"', page)
        self.assertIn("Ebnöther table 2", page)
        self.assertNotIn("cell width <b>", page)

    def test_a_result_links_to_a_web_source(self):
        self.save("claim", self.QUEST)
        self.turn_in(url="https://example.org/paper", src="A paper")
        self.assertIn('href="https://example.org/paper" target="_blank"', showwork_site.quests())

    def test_a_result_links_to_a_value_of_a_script(self):
        self.save("claim", self.QUEST)
        self.turn_in(ref="rde/rde_chamber:K")
        self.assertRegex(showwork_site.quests(),
                         r'Source: <a href="#/s/rde/rde_chamber\?go=\w+">Combustion chamber sizing: ')

    def test_a_script_value_follows_the_script_and_needs_no_typed_number(self):
        import types
        import showwork_quests as qmod
        self.save("claim", self.QUEST)
        found = self.turn_in(ref="rde/other:x", got="")
        self.assertEqual(found["got"], "")
        self.assertIsNone(found["number"])
        before = qmod.sheet_of
        try:
            for text in ("5 mm", "7 mm"):
                qmod.sheet_of = lambda script, text=text: types.SimpleNamespace(
                    title="Other", value=lambda symbol: types.SimpleNamespace(
                        text=text, label="X", key="v1"))
                self.assertIn(f"<b>{text}</b>", showwork_site.quests())
            qmod.sheet_of = lambda script: None
            self.assertIn("not there now", showwork_site.quests())
        finally:
            qmod.sheet_of = before

    def test_a_result_with_a_typed_number_still_needs_one(self):
        self.save("claim", self.QUEST)
        with self.assertRaisesRegex(ValueError, "what you got"):
            self.turn_in(got="")

    def test_the_source_of_a_result_must_be_a_real_kind_of_link(self):
        self.save("claim", self.QUEST)
        for bad, words in (({"url": "javascript:alert(1)"}, "http"),
                           ({"file": "../x.pdf"}, "Pick a file"),
                           ({"page": "ten", "file": "a.pdf"}, "whole number"),
                           ({"quote": "text"}, "Pick the file")):
            with self.assertRaisesRegex(ValueError, words):
                self.turn_in(**bad)

    def test_a_result_without_a_source_is_still_fine(self):
        self.save("claim", self.QUEST)
        self.turn_in()
        self.assertNotIn("claimsrc", showwork_site.quests())

    def test_an_edit_can_change_the_source(self):
        self.save("claim", self.QUEST)
        found = self.turn_in(url="https://example.org/a")
        self.save("fedit", {"result": found["id"], "got": "8.5", "how": "test", "text": "x",
                            "name": "Ben", "url": "https://example.org/b", "src": "New one"})
        page = showwork_site.quests()
        self.assertIn("https://example.org/b", page)
        self.assertNotIn("https://example.org/a", page)

    def test_the_claim_does_not_take_a_source(self):
        self.save("claim", {**self.QUEST, "url": "https://example.org/x"})
        self.assertNotIn("example.org", showwork_site.quests())

    def test_a_new_source_file_has_a_size_limit_and_a_name_rule(self):
        rules = json.loads(showwork_site.upload_rules())
        self.assertEqual(rules["mb"], showwork_site.MAX_UPLOAD_MB)
        ok = {"file": "run-3.pdf", "size": 1000, "title": "Soot foil run 3", "name": "Ana"}
        self.save("srcfile", ok, script="")
        self.assertEqual([u["file"] for u in json.loads(showwork_site.uploaded_sources())],
                         ["run-3.pdf"])
        big = showwork_site.MAX_UPLOAD_MB * 1024 * 1024 + 1
        for bad, words in (({"size": big}, "too big"), ({"size": 0}, "too big"),
                           ({"file": "run.exe"}, "PDF"), ({"file": "../x.pdf"}, "PDF"),
                           ({"name": "Claude"}, "person"), ({"file": "RUN-3.PDF"}, "there already")):
            with self.assertRaisesRegex(ValueError, words):
                self.save("srcfile", {**ok, **bad}, script="")

    def test_a_spreadsheet_keeps_its_google_link(self):
        ok = {"file": "budget.xlsx", "size": 1000, "title": "Budget", "name": "Ana"}
        for bad in ("javascript:alert(1)", "https://example.com/spreadsheets/d/1",
                    'https://docs.google.com/spreadsheets/d/1" onclick="x'):
            with self.assertRaisesRegex(ValueError, "docs.google.com"):
                self.save("srcfile", {**ok, "link": bad}, script="")
        link = "https://docs.google.com/spreadsheets/d/1aB-c_9/edit?gid=0#gid=0"
        self.save("srcfile", {**ok, "link": link}, script="")
        self.assertEqual(json.loads(showwork_site.uploaded_sources())[0]["link"], link)

    def test_a_value_can_come_from_a_hand_calculation(self):
        self.save("claim", self.QUEST)
        self.turn_in(how="calc")
        page = showwork_site.quests()
        self.assertIn("Good Will Hunting trophy", page)
        self.assertIn("hand calculation", page)
        self.assertIn("calc", [c["key"] for c in json.loads(showwork_site.marks())["how"]])

    def test_the_same_person_cannot_claim_twice(self):
        self.save("claim", self.QUEST)
        with self.assertRaisesRegex(ValueError, "already"):
            self.save("claim", {**self.QUEST, "name": "ana"})

    def test_a_quest_with_no_script(self):
        quest = self.save("quest", {"title": "Injector flow <b>", "how": "sim",
                                    "name": "Ben"}, script="")
        self.assertTrue(
            any((self.root / "records/general").glob("*-quest.json")))
        page = showwork_site.quests()
        self.assertIn("Injector flow &lt;b&gt;", page)
        self.save("claim", {"quest": quest["id"], "name": "Ana"}, script="")
        self.save("found", {"quest": quest["id"], "name": "Ana", "how": "sim",
                            "got": "0.7", "text": "CFD run"}, script="")
        self.assertIn("Neo trophy", showwork_site.quests())

    def test_edit_prioritize_and_comment(self):
        low = self.save("quest", {"title": "Low one", "how": "sim", "name": "Ben"},
                        script="")
        top = self.save("quest", {"title": "Top one", "how": "sim", "name": "Ben"},
                        script="")
        self.save("qedit", {"quest": top["id"], "title": "Top <i>one", "how": "test",
                            "priority": "high", "text": "New why", "name": "Ana"},
                  script="")
        self.save("qedit", {"quest": low["id"], "title": "Low one", "how": "sim",
                            "priority": "low", "name": "Ana"}, script="")
        note = self.save("qnote", {"quest": top["id"], "text": "Ask the lab",
                                   "name": "Cy"}, script="")
        page = showwork_site.quests()
        self.assertIn("Top &lt;i&gt;one", page)
        self.assertIn("High priority", page)
        self.assertIn("New why", page)
        self.assertIn("Ask the lab", page)
        self.assertLess(page.index("Top &lt;i&gt;one"), page.index("Low one"))
        # The latest edit wins, and removing a comment hides it.
        self.save("qedit", {"quest": top["id"], "title": "Top two", "how": "test",
                            "priority": "", "name": "Ana"}, script="")
        self.save("close", {"target": note["id"], "name": "Cy"}, script="")
        page = showwork_site.quests()
        self.assertIn("Top two", page)
        self.assertNotIn("Ask the lab", page)
        self.assertNotIn("High priority", page)
        with self.assertRaisesRegex(ValueError, "High, Medium or Low"):
            self.save("qedit", {"quest": top["id"], "title": "x", "priority": "urgent",
                                "name": "Ana"}, script="")
        with self.assertRaisesRegex(ValueError, "not open"):
            self.save("qnote", {"quest": "nope", "text": "x", "name": "Ana"}, script="")

    def test_edit_a_range_quest(self):
        self.save("qedit", {**self.QUEST, "title": "Cell size", "priority": "medium",
                            "text": "Needed for the gap"})
        page = showwork_site.quests()
        self.assertIn("Medium priority", page)
        self.assertIn("Needed for the gap", page)

    def test_a_quest_on_a_computed_value(self):
        self.save("quest", {"title": "Wave speed from CEA", "item": "D_CJ",
                            "how": "sim", "name": "Ben"})
        self.assertIn("3 open", showwork_site.quests())
        self.assertIn("wanted", showwork_site.script(CHAMBER))


class Trades(Folder):
    FIELDS = {"title": "Fuel <b>", "options": ["IPA", "Ethanol"], "name": "Ana",
              "rows": [{"label": "Cost", "cells": [
                  {"text": "$4 per liter", "source": "Vendor quote", "url": "https://example.com/q"},
                  {"text": "$3 per liter", "source": "", "url": ""}]},
                       {"label": "", "cells": [{"ref": CHAMBER + ":lam"},
                                               {"ref": CHAMBER + ":lam"}]}]}

    def test_a_trade_shows_values_and_sources(self):
        self.save("trade", self.FIELDS, script="")
        page = showwork_site.trades()
        self.assertIn("Fuel &lt;b&gt;", page)
        self.assertIn("$4 per liter", page)
        self.assertIn("Vendor quote", page)
        self.assertIn("no source yet", page)
        self.assertIn(showwork_site.load(CHAMBER).value("lam").text, page)
        self.assertIn(f"#/s/{CHAMBER}?go=", page)
        self.assertIn(CHAMBER, showwork_site.trade_choices())

    def test_a_program_cannot_sign_and_a_person_owns_the_trade(self):
        import showwork_avatar
        for name in ("Claude", "claude code", "Anthropic AI", "GPT-5"):
            self.assertTrue(showwork_avatar.is_ai(name), name)
        for name in ("Ana", "Mark", "Claudia", "Aiden", ""):
            self.assertFalse(showwork_avatar.is_ai(name), name)
        with self.assertRaises(ValueError):
            showwork_site.new_record("trade", "", json.dumps(
                {**self.FIELDS, "name": "Claude"}))
        # A record that an AI wrote before still shows, with no AI name on it.
        first = self.save("trade", self.FIELDS, script="")
        path = next(self.root.glob(f"records/**/{first['id']}*.json"))
        data = json.loads(path.read_text()); data["name"] = "Claude"
        path.write_text(json.dumps(data))
        page = showwork_site.trades()
        self.assertIn("no person yet", page)
        self.assertNotIn("Claude", page)
        self.save("trade", {**self.FIELDS, "title": "Fuel two", "trade": first["id"],
                            "name": "Mark"}, script="")
        page = showwork_site.trades()
        self.assertIn("made by", page)
        self.assertNotIn("no person yet", page)
        self.assertNotIn("Claude", page)

    def test_a_trade_can_name_a_winner_and_the_row_that_decided_it(self):
        rows = [{**self.FIELDS["rows"][0], "decided": True}, self.FIELDS["rows"][1]]
        good = {**self.FIELDS, "rows": rows, "winner": 1, "why": "Cheaper"}
        self.save("trade", good, script="")
        page = showwork_site.trades()
        self.assertIn("Winner: <b>Ethanol</b>", page)
        self.assertIn("Decided by <b>Cost</b>", page)
        self.assertIn("Cheaper", page)
        self.assertEqual(page.count("decided it"), 1)
        with self.assertRaises(ValueError):  # a deciding row needs a winner
            showwork_site.new_record("trade", "", json.dumps({**good, "winner": ""}))
        with self.assertRaises(ValueError):  # only one row decides
            showwork_site.new_record("trade", "", json.dumps(
                {**good, "rows": [{**r, "decided": True} for r in rows]}))
        with self.assertRaises(ValueError):  # the winner is option 0 or 1
            showwork_site.new_record("trade", "", json.dumps({**good, "winner": 2}))
        self.save("trade", {**self.FIELDS, "title": "Plain"}, script="")
        self.assertNotIn("Winner: <b>IPA", showwork_site.trades())

    def test_a_trade_with_three_options_shows_three_columns_after_an_edit(self):
        cell = lambda text: {"text": text, "source": "", "url": ""}
        three = {"title": "Fuel", "options": ["A", "B", "C"], "name": "Ana",
                 "rows": [{"label": "Cost", "cells": [cell("1"), cell("2"), cell("3")]}]}
        first = self.save("trade", three, script="")
        two = {**three, "options": ["A", "B"],
               "rows": [{"label": "Cost", "cells": [cell("1"), cell("2")]}]}
        edit = self.save("trade", {**two, "trade": first["id"]}, script="")
        page = showwork_site.trades()
        self.assertEqual(page.count("<th class="), 2)
        # The newest record of a trade wins, so a three-option edit restores it.
        self.save("trade", {**three, "trade": first["id"]}, script="")
        page = showwork_site.trades()
        self.assertEqual(page.count("<th class="), 3)
        self.assertEqual(page.count("<td"), 3)

    def test_the_picker_offers_every_value_a_trade_can_save(self):
        # A trade may point at a value that a page takes from another page.
        # The editor must list it, or the edit fails with "Pick a script and a value".
        sheets = [(i, s) for i, s, _ in showwork_site.load_all() if s]
        offered = {(sid, row[0]) for sid, _, rows in json.loads(
            showwork_site.trade_choices()) for row in rows}
        for sid, sheet in sheets:
            for v in sheet.values:
                self.assertIn((sid, v.symbol), offered, f"{sid}:{v.symbol}")
        self.assertIn("saved earlier", open("site/trades.js", encoding="utf-8").read())

    def test_no_saved_record_has_an_id_from_the_future(self):
        # The newest id wins. An id from the future hides every real edit after it.
        from datetime import datetime, timedelta, timezone
        limit = (datetime.now(timezone.utc) + timedelta(minutes=10)).strftime("%Y%m%d-%H%M%S")
        for r in showwork.read_records(HERE / "records"):
            self.assertLessEqual(r["id"][:15], limit, r["id"])

    def test_edit_and_remove_a_trade(self):
        first = self.save("trade", self.FIELDS, script="")
        self.save("trade", {**self.FIELDS, "title": "Fuel two", "trade": first["id"]},
                  script="")
        page = showwork_site.trades()
        self.assertIn("Fuel two", page)
        self.assertEqual(page.count('class="trade"'), 1)
        self.save("close", {"target": first["id"], "name": "Ana"}, script="")
        self.assertNotIn("Fuel two", showwork_site.trades())

    def test_a_trade_can_have_three_options(self):
        three = {**self.FIELDS, "options": ["IPA", "Ethanol", "Methanol"],
                 "rows": [{"label": "Cost", "cells": [{"text": "1"}, {"text": "2"}, {"text": "3"}]}]}
        self.save("trade", three, script="")
        page = showwork_site.trades()
        self.assertIn(">Methanol</th>", page)
        self.assertEqual(page.count("<td"), 3)
        self.save("trade", {**three, "winner": 2}, script="")
        self.assertIn("Winner: <b>Methanol</b>", showwork_site.trades())
        two_cells = {**three, "rows": [{"label": "Cost", "cells": [{"text": "1"}, {"text": "2"}]}]}
        with self.assertRaisesRegex(ValueError, "cell for each"):
            self.save("trade", two_cells, script="")
        with self.assertRaisesRegex(ValueError, "different"):
            self.save("trade", {**three, "options": ["IPA", "Ethanol", "ipa"]}, script="")

    def test_a_trade_can_have_four_options(self):
        four = {**self.FIELDS, "options": ["304", "316", "Copper", "Aluminum"],
                "rows": [{"label": "Cost", "cells": [{"text": str(i)} for i in range(4)]}]}
        self.save("trade", {**four, "winner": 3}, script="")
        page = showwork_site.trades()
        self.assertEqual(page.count("<td"), 4)
        self.assertIn("Winner: <b>Aluminum</b>", page)
        with self.assertRaisesRegex(ValueError, "both"):
            self.save("trade", {**four, "options": ["a", "b", "c", "d", "e"]}, script="")

    def test_bad_trades(self):
        for change, word in (({"title": ""}, "title"),
                             ({"options": ["IPA", "ipa"]}, "different"),
                             ({"options": ["IPA", ""]}, "both"),
                             ({"rows": []}, "row"),
                             ({"rows": [{"label": "x", "cells": [{"ref": "nope:x"}, {"text": "1"}]}]},
                              "not there"),
                             ({"rows": [{"label": "", "cells": [{"text": "1"}, {"text": "2"}]}]},
                              "Name each row"),
                             ({"rows": [{"label": "x", "cells": [
                                 {"text": "1", "url": "javascript:alert(1)"}, {"text": "2"}]}]},
                              "https")):
            with self.assertRaisesRegex(ValueError, word):
                self.save("trade", {**self.FIELDS, **change}, script="")


class ScriptNumbers(unittest.TestCase):
    def test_a_script_keeps_its_number(self):
        saved = {"a/one": 1, "a/two": 2, "a/gone": 3}
        numbers = showwork.number_scripts(saved, {"a/one", "a/two", "a/new", "a/newer"})
        self.assertEqual(numbers["a/one"], 1)
        self.assertEqual(numbers["a/two"], 2)
        self.assertEqual(numbers["a/new"], 4)  # the next after the highest, 3
        self.assertEqual(numbers["a/newer"], 5)
        self.assertNotIn("a/gone", numbers)

    def test_every_real_script_has_one_unique_number(self):
        numbers = showwork.script_numbers(HERE)
        self.assertEqual(len(set(numbers.values())), len(numbers))
        saved = json.loads((HERE / "scripts" / "numbers.json").read_text())
        self.assertEqual(saved, numbers, "Run python3 scripts/rde/_lint.py to number new scripts.")
        self.assertFalse(any(i.startswith("tutorial/") for i in numbers))

    def test_zero_and_negative_numbers_show(self):
        self.assertIn(">0<", showwork_site.script("rde/test_burn"))
        self.assertIn(">-1<", showwork_site.script(CHAMBER))

    def test_the_number_shows_on_the_page_and_the_card(self):
        self.assertIn('class="snum"', showwork_site.script(CHAMBER))
        self.assertIn('class="snum"', showwork_site.home())


class Tooltips(unittest.TestCase):
    def test_every_icon_says_what_it_is(self):
        self.assertEqual(set(showwork_marks.ICONS), set(showwork_marks.TIPS))
        for name in showwork_marks.ICONS:
            self.assertIn('data-tip="', showwork_marks.icon(name))

    def test_every_icon_on_a_page_has_a_tooltip(self):
        for html in (showwork_site.tutorial(), showwork_site.quests(),
                     showwork_site.script(CHAMBER), showwork_site.home()):
            for tag in re.findall(r'<svg class="ico"[^>]*>|<i class="dot[^>]*>', html):
                self.assertIn("data-tip=", tag)


class Characters(Folder):
    def setUp(self):
        super().setUp()
        self.addCleanup(showwork_site.set_me, "{}")

    def claim(self, name, character):
        return self.save("person", {"name": name, "character": character}, script="")

    def test_there_are_thirty_and_each_one_draws(self):
        self.assertEqual(len(CHARACTERS), 30)
        drawings = set()
        for character in CHARACTERS:
            svg = showwork_avatar.draw(character)
            self.assertNotIn("{", svg, character)
            ElementTree.fromstring(svg)  # fails if the drawing is not well formed
            drawings.add(svg)
        self.assertEqual(len(drawings), 30)

    def test_a_claimed_character_shows_next_to_the_name(self):
        record = self.claim("Ana", "peach")
        self.assertEqual(record["character"], "peach")
        self.assertTrue(any((self.root / "records/people").glob("*-person.json")))
        self.save("comment", {"name": "Ana", "item": "T_0", "text": "Hi"})
        self.assertIn(showwork_avatar.draw("peach", "Ana (Princess Peach)"),
                      showwork_site.script(CHAMBER))
        page = showwork_site.me_page()
        self.assertIn('data-signin="Ana"', page)
        self.assertIn("29 of 30 are free", page)
        self.assertIn("Princess Peach: Ana claimed it", page)

    def test_nobody_can_take_a_claimed_character(self):
        self.claim("Ana", "peach")
        with self.assertRaisesRegex(ValueError, "Ana already claimed Princess Peach"):
            self.claim("Bo", "peach")

    def test_a_new_claim_gives_up_the_old_one(self):
        self.claim("Ana", "peach")
        self.claim("ana", "mario")
        self.claim("Bo", "peach")  # free again

    def test_the_first_of_two_saved_claims_wins(self):
        # Two people can commit the same character before either one reloads.
        showwork_avatar.use([
            {"type": "person", "id": "2", "script": "", "name": "Bo", "character": "boo"},
            {"type": "person", "id": "1", "script": "", "name": "Ana", "character": "boo"},
        ])
        self.assertEqual(showwork_avatar.owner("boo"), "Ana")
        self.assertEqual(showwork_avatar.of("Bo"), "")

    def test_a_claim_needs_a_name_and_a_real_character(self):
        with self.assertRaisesRegex(ValueError, "name"):
            self.claim("", "mario")
        with self.assertRaisesRegex(ValueError, "character"):
            self.claim("Ana", "sonic")

    def test_a_bad_name_cannot_inject(self):
        self.claim('"><img src=x>', "toad")
        self.assertNotIn("<img src=x", showwork_site.me_page())

    def test_your_claim_shows_on_your_computer_before_you_share_it(self):
        self.save("comment", {"name": "Zed", "item": "T_0", "text": "Hi"})
        showwork_site.set_me(json.dumps({"name": "Zed", "character": "luigi"}))
        page = showwork_site.me_page()
        self.assertIn("You play as <b>Luigi</b>", page)
        self.assertIn("Your team cannot see your claim yet", page)
        self.assertIn('data-tip="Zed (Luigi)"', showwork_site.script(CHAMBER))
        self.claim("Zed", "luigi")
        self.assertNotIn("cannot see your claim", showwork_site.me_page())

    def test_it_says_when_somebody_else_was_first(self):
        self.claim("Ana", "wario")
        showwork_site.set_me(json.dumps({"name": "Zed", "character": "wario"}))
        self.assertIn("Ana claimed Wario first", showwork_site.me_page())


class Tutorial(unittest.TestCase):
    def test_practice_stays_off_the_real_pages(self):
        for html in (showwork_site.home(), showwork_site.chain_map(),
                     showwork_site.quests()):
            self.assertNotIn("#/s/tutorial", html)
            self.assertNotRegex(html, r"\bSam\b")
        self.assertNotIn("tutorial", showwork_site.folders())
        self.assertNotIn("tutorial", showwork_site.script_list())
        self.assertNotRegex(showwork_site.me_page(), r"\bSam\b")

    def test_the_tutorial_page_has_every_feature(self):
        html = showwork_site.tutorial()
        for part in ("Practice mode", 'id="trial"', 'id="sweep"', "data-accept=",
                     "data-sign", "data-flag", "data-comment", "Practice quests",
                     "data-claim", 'id="practice-map"', "What each icon means",
                     "Sam", "Plot twist"):
            self.assertIn(part, html)

    def test_the_friend_arrives_in_the_second_chapter(self):
        before = showwork_site.tutorial(friend=False)
        after = showwork_site.tutorial(friend=True)
        self.assertNotIn("· Sam</button>", before)
        self.assertNotIn("Plot twist", before)
        self.assertIn("· Sam</button>", after)

    def test_the_first_version_has_no_check_from_sam(self):
        code = (HERE / "scripts" / "tutorial" / "ebike.py").read_text()
        first = showwork_site.first_version(code)
        compile(first, "ebike.py", "exec")
        self.assertNotIn("Sam", first.split('"""', 2)[2])
        self.assertLess(len(first), len(code))
        added = showwork_site.sams_change(code)
        self.assertIn("sheet.check(d", added)
        self.assertTrue(added.startswith("# ---- Added by Sam"))
        self.assertEqual(showwork_site.first_version("x = 1\n"), "x = 1\n")

    def test_each_station_is_a_section_for_the_left_map(self):
        html = showwork_site.tutorial()
        heads = html.count('<h2 class="station">')
        sections = re.findall(r'<section class="stn" id="([\w-]+)" data-title="([^"]+)">'
                              r'(<h2 class="station">)?', html)
        self.assertEqual(sum(bool(h) for _, _, h in sections), heads)
        ids = [i for i, _, _ in sections]
        self.assertEqual(ids[:2], ["summary", "answers"])
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("practice-quests", ids)

    def test_a_practice_save_goes_to_the_practice_folder(self):
        file = json.loads(showwork_site.new_record(
            "claim", "tutorial/ebike",
            json.dumps({"name": "Ana", "quest": "range:CdA"})))
        self.assertTrue(file["path"].startswith("records/tutorial/"))


class FiguresAndData(Folder):
    def script(self, text):
        path = self.root / "scripts" / "t" / "one.py"
        path.parent.mkdir(exist_ok=True)
        path.write_text("from showwork import Equation, Sheet, Source\n"
                        "sheet = Sheet('One')\n" + text)
        return self.load("t/one")

    def test_a_traced_figure_agrees_with_the_answer(self):
        sheet = self.load("tutorial/ebike")
        d, v = sheet.value("d"), sheet.value("v")
        line, table = sheet.figures[0], sheet.figures[3]
        self.assertTrue(line["traced"])
        at_20 = line["x"].index(20.0)
        self.assertAlmostEqual(line["series"][0]["y"][at_20], d.shown)
        row = next(r for r in table["rows"] if r[0] == 20)
        self.assertAlmostEqual(row[-1], d.shown)
        self.assertAlmostEqual(sheet.at(d, {v: 20}), d.shown)

    def test_the_ebike_has_2d_3d_and_table(self):
        kinds = [f["kind"] for f in self.load("tutorial/ebike").figures]
        self.assertEqual(kinds, ["line", "line", "surface", "table", "path3d"])

    def test_lists_from_the_code_are_marked_and_thinned(self):
        sheet = self.script("xs = list(range(5000))\n"
                            "sheet.plot('p', x=xs, y={'y': xs})\n"
                            "sheet.table('t', {'a': xs})\n")
        plot, table = sheet.figures
        self.assertFalse(plot["traced"])
        self.assertLess(len(plot["x"]), 620)
        self.assertEqual(plot["x"][-1], 4999)
        self.assertLess(len(table["rows"]), 620)

    def test_a_bad_figure_says_what_is_wrong(self):
        with self.assertRaisesRegex(ValueError, "has 2 numbers. It needs 3"):
            self.script("sheet.plot('p', x=[1, 2, 3], y={'y': [1, 2]})\n")

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "no matplotlib")
    def test_a_matplotlib_figure_shows_with_its_numbers(self):
        sheet = self.script("import matplotlib.pyplot as plt\n"
                            "plt.plot([0, 1, 2], [0, 1, 4], label='sq')\n"
                            "plt.title('Squares')\n"
                            "plt.axhline(1)\n")
        (figure,) = sheet.figures
        self.assertEqual(figure["title"], "Squares")
        self.assertTrue(figure["source"].startswith("data:image/"))
        self.assertEqual([line["y"] for line in figure["lines"]], [[0, 1, 4]])

    def test_the_page_has_every_number_as_a_table(self):
        sheet = self.load("tutorial/ebike")
        html = showwork_page.body(sheet, "x.py", web=True)
        self.assertIn("All numbers in one table", html)
        self.assertEqual(html.count('class="figure-data"'), len(sheet.figures))


class MapOnTheLeft(unittest.TestCase):
    def test_it_shows_parts_that_are_not_open_yet(self):
        js = (HERE / "site" / "legend.js").read_text()
        self.assertIn("this.parts.length < 2", js)  # a page with one part has no map
        self.assertNotIn("filter(p => !p.hidden).length", js)

    def test_it_never_vanishes_on_a_narrow_screen(self):
        css = (HERE / "site" / "style.css").read_text()
        self.assertNotIn("#rail{display:none}", css)
        self.assertIn("max-width:1239px) and (min-width:920px", css)  # numbers only
        self.assertIn("max-width:919px", css)  # a tab at the left edge


class TutorialChecklist(unittest.TestCase):
    """Each thing to do in the tutorial checks itself off. Only the reader moves on."""

    def setUp(self):
        self.tutorial = (HERE / "site" / "tutorial.js").read_text()
        steps = self.tutorial.split("const STEPS = [")[1].split("\n];")[0]
        lists = re.findall(r"todo: (\[.*?\]),\s*chapter", steps, re.S)
        self.keys = [k for one in lists for k in re.findall(r"\[\'([a-z]+(?::[a-z]+)?)\', \'", one)]
        self.everything = "".join(f.read_text() for f in (HERE / "site").glob("*.js"))

    def test_every_item_has_a_source(self):
        # A save of this type reports itself to the guide (store.js: tour.did(record.type)).
        saved = {"claim", "found", "version", "signoff", "report"}
        # A save of another type counts as a step (SAVES in tutorial.js).
        saved |= set(re.findall(r": \'([a-z]+)\'", re.search(r"const SAVES = \{(.*?)\}", self.tutorial).group(1)))
        self.assertGreater(len(self.keys), 14)
        for key in self.keys:
            with self.subTest(key=key):
                self.assertTrue(key in saved or f"did('{key}')" in self.everything,
                                f"nothing marks {key} as done")

    def test_only_the_reader_moves_the_guide(self):
        code = self.tutorial + (HERE / "site" / "import.js").read_text()
        # The only two calls are the Next and Back buttons.
        self.assertEqual(re.findall(r"\.move\((.*?)\)", code), ["1", "-1"])
        self.assertIn("what === 'next') this.move(1)", self.tutorial)
        for gone in ("auto()", "Stay here", "pause:"):
            self.assertNotIn(gone, self.tutorial)

    def test_a_step_with_a_hint_has_something_to_do(self):
        steps = self.tutorial.split("const STEPS = [")[1].split("\n];")[0]
        hinted = [s for s in re.split(r"\{key: (?=')", steps) if "hint:" in s]
        self.assertGreater(len(hinted), 6)
        for step in hinted:
            with self.subTest(step=step.split(",")[0]):
                self.assertIn("todo:", step)

    def test_the_import_steps_are_checked_off(self):
        code = (HERE / "site" / "import.js").read_text() + self.tutorial
        for key in ("import:drop", "import:open"):
            self.assertIn(f"did('{key}')", code)
        self.assertIn("import:download", self.tutorial)


class TutorialHighlight(unittest.TestCase):
    """The highlight sits in the page, stays dark out of sight, and points the way."""

    def setUp(self):
        self.js = (HERE / "site" / "tutorial.js").read_text()
        self.css = (HERE / "site" / "style.css").read_text()

    def test_it_scrolls_with_the_page_and_does_not_slide(self):
        base = re.search(r"\.spot\{(.*?)\}", self.css, re.S).group(1)
        self.assertIn("position:absolute", base)  # it scrolls with the page, with no lag
        self.assertNotIn("transition", base)  # a slide on each move is a lag
        self.assertIn(".spot.glide{transition", self.css)  # only for a new target

    def test_the_page_stays_dark_out_of_sight(self):
        self.assertNotIn("this.spot.hidden = !seen", self.js)
        self.assertIn("The highlight is above", self.js)
        self.assertIn("The highlight is below", self.js)
        self.assertIn(".tour-arrow", self.css)

    def test_it_measures_the_window_without_scrollbars(self):
        frame = self.js[self.js.index("  frame() {"):]
        self.assertIn("clientWidth", frame)
        self.assertNotIn("innerWidth", frame)

    def test_a_step_points_at_what_the_action_opened(self):
        self.assertIn("after: ['#walk details.step[open]']", self.js)

    def test_new_parts_say_so(self):
        self.assertIn("data-new", self.js)
        self.assertIn("New on the page", self.js)
        self.assertIn('section.stn[data-new]::before{content:"New"', self.css)
        self.assertIn("body.calm", self.css)


class CalmMoves(unittest.TestCase):
    """Nothing opens or jumps without the reader, and the card has its own place."""

    def setUp(self):
        self.js = {f.name: f.read_text() for f in (HERE / "site").glob("*.js")}
        self.css = (HERE / "site" / "style.css").read_text()

    def test_the_guide_opens_nothing(self):
        tutorial = self.js["tutorial.js"]
        self.assertIn("function reachable(el)", tutorial)
        for gone in (".open = true", "notes.set(true)"):
            self.assertNotIn(gone, tutorial)
        self.assertIn('content:"Click to open"', self.css)

    def test_the_page_scrolls_with_a_ramp(self):
        for name, code in self.js.items():
            with self.subTest(name=name):
                self.assertNotIn("scrollIntoView", code)
        self.assertIn("function rampTo(y)", self.js["report.js"])
        self.assertIn("prefers-reduced-motion", self.js["report.js"])

    def test_an_opened_part_lights_up(self):
        self.assertIn("flash(summary.parentElement)", self.js["report.js"])
        self.assertIn("@keyframes flash", self.css)

    def test_the_card_has_its_own_column(self):
        self.assertIn("body.touring{padding-right:348px}", self.css)
        self.assertNotIn(".beside", self.css)


class MapIsCentered(unittest.TestCase):
    def test_the_map_is_in_the_middle_of_the_screen(self):
        css = (HERE / "site" / "style.css").read_text()
        self.assertIn("#rail{position:fixed;top:50%;transform:translateY(-50%)", css)


class Stations(Folder):
    def titles(self, html):
        return [re.sub(r"<[^>]+>", "", m).split("  ")[0].strip()
                for m in re.findall(r'<h2 class="station">(.*?)</h2>', html)]

    def test_the_parts_of_a_page_have_a_class_in_order(self):
        html = showwork_page.body(self.load("tutorial/ebike"), "x.py", web=True)
        names = [t.split(" click")[0].split(" nothing")[0] for t in self.titles(html)]
        self.assertEqual(names[:4], ["Answers", "Figures", "Experiment", "Data"])
        self.assertIn("Every step, in order", names[4])

    def test_a_page_without_figures_has_fewer_parts(self):
        html = showwork_page.body(self.load(CHAMBER), "x.py", web=True)
        self.assertNotIn(">Figures<", html)

    def test_the_css_numbers_them(self):
        css = (HERE / "site" / "style.css").read_text()
        self.assertIn("counter-increment:station", css)
        self.assertIn("counter(station)", css)


class OldScripts(Folder):
    OLD = "tutorial/old_charger"

    def change(self, ending, old, new):
        path = self.root / "scripts" / f"{self.OLD}{ending}"
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))

    def test_each_number_agrees_with_the_old_code(self):
        sheet = self.load(self.OLD)
        self.assertEqual({v.matches for v in sheet.values if not v.code}, {True})
        self.assertAlmostEqual(sheet.value("t_slow").shown, 2.93, places=2)
        self.assertIn("Total:", sheet.printed)

    def test_a_wrong_template_shows_as_wrong(self):
        self.change(".audit.json", "0.8 * E / P_in", "0.9 * E / P_in")
        v = self.load(self.OLD).value("t_fast")
        self.assertIs(v.matches, False)
        self.assertEqual(v.status, "fail")

    def test_code_that_does_not_run_still_shows_the_template(self):
        self.change(".py", "battery_wh = 500", "import not_a_real_library")
        sheet = self.load(self.OLD)
        self.assertIn("not_a_real_library", sheet.legacy["error"])
        self.assertAlmostEqual(sheet.value("t_slow").shown, 2.93)
        self.assertIn("did not run", showwork_page.body(sheet, "x.py", web=True))

    def test_a_number_from_a_loop_never_moves(self):
        sheet = self.load(self.OLD)
        self.assertFalse(sheet.movable(sheet.value("t_all")))
        self.assertTrue(sheet.movable(sheet.value("t_fast")))
        self.assertIsNone(sheet.spread(sheet.value("t_all")))
        self.assertIsNotNone(sheet.spread(sheet.value("t_fast")))
        html = showwork_page.sweep_controls(sheet)
        self.assertNotIn('value="t_all"', html)

    def test_test_values_move_the_math_and_keep_the_comparison(self):
        sheet = Run(self.root, {self.OLD: {"P_c": 240}}).load(self.OLD)
        self.assertAlmostEqual(sheet.value("t_fast").shown, 400 / 204)
        self.assertTrue(sheet.value("t_fast").matches)

    def test_a_template_cannot_run_code(self):
        self.change(".audit.json", "P_in = P_c * eta",
                    "P_in = __import__('os').system('true') + P_c * eta")
        with self.assertRaisesRegex(ValueError, "cannot contain"):
            self.load(self.OLD)

    def test_an_unknown_symbol_is_named(self):
        self.change(".audit.json", '"results": ["t_all"', '"results": ["nope"')
        with self.assertRaisesRegex(ValueError, "'nope'"):
            self.load(self.OLD)


class Bundles(Folder):
    def test_one_file_can_hold_many_records(self):
        records = [{"type": "comment", "id": f"20260101-00000{i}-abcd",
                    "script": CHAMBER, "item": "n_H2", "kind": "note",
                    "name": "Jo", "text": f"note {i}", "date": "2026-01-01"}
                   for i in (1, 2)]
        folder = self.root / "records" / "inbox"
        folder.mkdir(parents=True)
        (folder / "x-bundle.json").write_text(
            json.dumps({"type": "bundle", "records": records + [{"junk": 1}]}))
        (folder / "same-again.json").write_text(json.dumps(records[0]))
        found = [r["text"] for r in self.load().records]
        self.assertEqual(found, ["note 1", "note 2"])


class Reports(Folder):
    def report(self, **fields):
        return self.save("report", {"what": "bug", "title": "It broke", **fields},
                         script="")

    def test_anonymous_keeps_no_name(self):
        r = self.report(name="Sam", anonymous="on")
        self.assertEqual(r["name"], "")
        self.assertIn("Anonymous", showwork_site.reports())

    def test_it_needs_a_name_or_anonymous(self):
        with self.assertRaisesRegex(ValueError, "anonymous"):
            self.report()

    def test_fixed_and_open_again(self):
        r = self.report(name="Sam")
        self.assertIn("Fixed <span>0 reports", showwork_site.reports())
        self.save("fix", {"report": r["id"], "state": "fixed", "name": "Mo"}, script="")
        self.assertIn("Fixed <span>1 report<", showwork_site.reports())
        self.save("fix", {"report": r["id"], "state": "open", "name": "Sam"}, script="")
        self.assertIn("Not fixed yet <span>1 report<", showwork_site.reports())
        self.assertIn("Open again", showwork_site.reports())

    def test_practice_reports_stay_on_the_tutorial(self):
        self.report(title="Practice only", name="Sam", practice=True)
        self.assertNotIn("Practice only", showwork_site.reports())
        self.assertIn("Practice only", showwork_site.tutorial())

    def test_a_report_that_is_not_shared_says_so(self):
        r = self.report(name="Sam")
        self.assertIn("only on this computer",
                      showwork_site.reports(json.dumps([r["id"]])))
        self.assertNotIn("only on this computer", showwork_site.reports())


class NotesForAnAI(Folder):
    def test_it_lists_open_comments_flags_and_problems(self):
        note = self.save("comment", {"item": "n_H2", "kind": "note", "name": "Jo",
                                     "text": "Use the 2023 data."})
        self.save("comment", {"item": "n_H2", "kind": "expect", "name": "Mo",
                              "low": 3, "high": 5})
        self.save("flag", {"item": "n_H2", "level": "warn", "name": "Jo",
                           "text": "Looks low."})
        self.save("close", {"target": note["id"], "name": "Mo"})
        text = showwork_site.comments_text(CHAMBER)
        self.assertIn("SCRIPT scripts/rde/rde_chamber.py", text)
        self.assertNotIn("Use the 2023 data.", text)  # closed
        self.assertIn("expects 3 to 5", text)
        self.assertIn("Flag on", text)
        self.assertIn("Looks low.", text)

    def test_it_says_when_there_is_nothing(self):
        self.assertIn("No open comments.", showwork_site.comments_text(CHAMBER))

    def test_every_script_when_none_is_named(self):
        text = showwork_site.comments_text()
        self.assertIn("scripts/rde/rde_chamber.py", text)
        self.assertNotIn("scripts/tutorial/", text)

    def test_it_gives_the_code_and_the_template(self):
        text = showwork_site.script_files("tutorial/old_charger")
        self.assertIn("----- scripts/tutorial/old_charger.py -----", text)
        self.assertIn("----- scripts/tutorial/old_charger.audit.json -----", text)
        self.assertIn("battery_wh", text)


class Links(Folder):
    """The website feeds one script from another."""

    def link(self, item="t_burn", source=CHAMBER, value="f", script=BURN):
        return self.save("link", {"item": item, "source": source, "source_item": value},
                         script=script)

    def own(self, unit_of="mm"):
        """A new script with one starting value, saved as an upload."""
        code = ('from showwork import Sheet\n'
                'sheet = Sheet("Mount")\n'
                f'd = sheet.input("d", 5, "{unit_of}", "Ring diameter", why="w")\n'
                'sheet.results(d)\n')
        self.save("upload", {"code": code}, script="mine/mount")

    def test_a_link_moves_the_number_and_its_failures(self):
        self.own("kg/s")
        self.link("d", CHAMBER, "mdot", script="mine/mount")
        mount = self.load("mine/mount")
        flow = self.load(CHAMBER).value("mdot")
        self.assertAlmostEqual(mount.value("d").shown, flow.shown)
        self.assertEqual(mount.value("d").status, "fail")  # the flow failed upstream
        self.assertEqual(mount.value("d").group, "linked")
        self.assertIn("The script itself says 5", showwork_site.script("mine/mount"))

    def test_remove_the_link(self):
        self.own()
        self.link("d", CHAMBER, "d_c", script="mine/mount")
        self.save("link", {"item": "d", "source": ""}, script="mine/mount")
        self.assertEqual(self.load("mine/mount").value("d").shown, 5)

    def test_units_must_match(self):
        self.own()
        with self.assertRaisesRegex(ValueError, "units do not match"):
            self.link("d", CHAMBER, "mdot", script="mine/mount")

    def test_a_page_cannot_feed_itself(self):
        with self.assertRaisesRegex(ValueError, "cannot take a number from itself"):
            self.link("t_burn", BURN, "t_burn")

    def test_a_loop_between_two_web_links_is_refused(self):
        one = ('from showwork import Sheet\nsheet = Sheet("One")\n'
               'a = sheet.input("a", 1, "m", "Length a", why="w")\nsheet.results(a)\n')
        self.save("upload", {"code": one}, script="mine/one")
        self.save("upload", {"code": one.replace("One", "Two")}, script="mine/two")
        self.link("a", "mine/two", "a", script="mine/one")
        with self.assertRaisesRegex(ValueError, "A loop cannot work"):
            self.link("a", "mine/one", "a", script="mine/two")
        offered = [s["id"] for s in json.loads(showwork_site.link_choices("mine/two"))["sources"]]
        self.assertNotIn("mine/one", offered)

    def test_a_link_in_the_code_stays_in_the_code(self):
        with self.assertRaisesRegex(ValueError, "stays in the code"):
            self.link("mdot", CHAMBER, "mdot")

    def test_a_link_that_stops_working_keeps_the_page(self):
        self.own()
        self.link("d", CHAMBER, "d_c", script="mine/mount")
        self.edit('d_c = sheet.step', 'gone = 1\nd_c = sheet.step')
        self.edit('"d_c", "mm"', '"d_other", "mm"')
        mount = self.load("mine/mount")
        self.assertEqual(mount.value("d").shown, 5)
        self.assertEqual(mount.value("d").status, "fail")

    def test_the_map_shows_the_web_link(self):
        self.own()
        self.link("d", CHAMBER, "d_c", script="mine/mount")
        self.assertIn("Ring diameter", showwork_site.chain_map())
        self.assertIn("data-link-map", showwork_site.chain_map())


class Uploads(Folder):
    """A new version of a script, uploaded on the website."""

    def code(self, old, new, script=CHAMBER):
        text = Run(self.root).code_of(script)[0]
        self.assertIn(old, text)
        return text.replace(old, new)

    def test_a_new_file_keeps_the_address_comments_and_links(self):
        self.save("comment", {"item": "T_0", "kind": "note", "text": "Warm day?", "name": "Jo"})
        self.save("upload", {"code": self.code('"T_0", 298.15', '"T_0", 320'), "note": "Hot day"})
        sheet = self.load()
        self.assertEqual(sheet.value("T_0").shown, 320)
        self.assertEqual(len(sheet.comments("T_0")), 1)
        burn = self.load(BURN)
        self.assertAlmostEqual(burn.value("mdot").shown, sheet.value("mdot").shown)
        page = showwork_site.script(CHAMBER)
        self.assertIn("File versions", page)
        self.assertIn("Hot day", page)
        first = json.loads(showwork_site.download(CHAMBER, "file"))[0]
        self.assertEqual(first[0], "rde_chamber.py")
        self.assertIn('"T_0", 298.15', first[1])
        self.assertIn('"T_0", 320', json.loads(showwork_site.download(CHAMBER))[0][1])

    def test_an_earlier_file_can_come_back(self):
        old = Run(self.root).code_of(CHAMBER)[0]
        self.save("upload", {"code": self.code('"T_0", 298.15', '"T_0", 320')})
        self.save("upload", {"code": old})
        self.assertEqual(self.load().value("T_0").shown, 298.15)

    def test_a_file_that_breaks_a_link_is_refused(self):
        with self.assertRaisesRegex(ValueError, "takes Mass flow"):
            self.save("upload", {"code": self.code('"mdot", "kg/s"', '"flow", "kg/s"')})

    def test_a_file_that_does_not_run_is_refused(self):
        with self.assertRaises(SyntaxError):
            self.save("upload", {"code": "def ("})

    def test_the_same_file_is_refused(self):
        with self.assertRaisesRegex(ValueError, "same file"):
            self.save("upload", {"code": Run(self.root).code_of(CHAMBER)[0]})

    def test_a_later_edit_of_the_file_wins(self):
        self.save("upload", {"code": self.code('"T_0", 298.15', '"T_0", 320')})
        self.edit('"T_0", 298.15', '"T_0", 250')
        self.assertEqual(self.load().value("T_0").shown, 250)

    def test_the_preview_shows_what_changes(self):
        found = json.loads(showwork_site.upload_preview(
            CHAMBER, self.code('"T_0", 298.15', '"T_0", 320')))
        self.assertEqual(len(found["answers"]), 6)
        self.assertNotEqual(*found["answers"][4][1:3])  # the mass flow moves

    def test_a_name_cannot_leave_the_folder(self):
        with self.assertRaisesRegex(ValueError, "Use another name"):
            self.save("upload", {"code": "x = 1"}, script="../outside")

    def test_an_old_script_takes_a_new_version(self):
        script = "tutorial/old_charger"
        code, template = Run(self.root).code_of(script)
        with self.assertRaisesRegex(ValueError, "Use another name"):
            self.save("upload", {"code": code, "template": template}, script=script)
        shutil.copy(self.root / f"scripts/{script}.py", self.root / "scripts/charger.py")
        shutil.copy(self.root / f"scripts/{script}.audit.json", self.root / "scripts/charger.audit.json")
        self.save("upload", {"code": code, "template": template.replace("How long to charge", "Charge")},
                  script="charger")
        self.assertIn("Charge the e-bike", self.load("charger").title)


class PageStatus(Folder):
    def status(self, state, script=BURN, **more):
        return self.save("status", {"state": state, "name": "Jo", **more}, script=script)

    def test_delete_hides_a_page_and_restore_brings_it_back(self):
        self.status("deleted", reason="Old")
        home = showwork_site.home()
        self.assertIn("Deleted pages", home)
        self.assertNotIn('class="card" href="#/s/rde/test_burn"', home)
        self.assertNotIn("Propellant for one test burn", showwork_site.chain_map())
        self.assertIn("This page is deleted", showwork_site.script(BURN))
        self.status("active")
        self.assertNotIn("Deleted pages", showwork_site.home())

    def test_a_page_that_others_use_cannot_be_deleted(self):
        with self.assertRaisesRegex(ValueError, "takes a number from this page"):
            self.status("deleted", script=CHAMBER)

    def test_an_archived_source_warns_the_next_page(self):
        self.status("archived", script=CHAMBER, reason="New design")
        burn = self.load(BURN)
        labels = [c.label for c in burn.value("mdot").checks]
        self.assertIn("Mass flow comes from an archived page", labels)
        self.assertIn("Archived pages", showwork_site.home())

    def test_it_needs_a_name(self):
        with self.assertRaisesRegex(ValueError, "Type your name"):
            self.save("status", {"state": "archived"}, script=BURN)

    def test_a_broken_script_can_be_deleted(self):
        (self.root / "scripts/bad.py").write_text("def (")
        self.status("deleted", script="bad")
        self.assertIn("Deleted pages", showwork_site.home())


class Sorting(Folder):
    """Values that the team tunes come first. Standard values come after."""

    def groups(self, script=CHAMBER):
        return {k: [v.symbol for v in found]
                for k, found in self.load(script).sorted_inputs().items()}

    def test_guesses_come_first_and_facts_after(self):
        found = self.groups("tutorial/ebike")
        self.assertEqual(found["judgment"], ["C_r", "CdA", "v", "eta"])
        self.assertEqual(found["standard"], ["E", "m", "g", "rho", "L"])
        self.assertIn("gamma", self.groups()["judgment"])
        self.assertIn("R", self.groups()["standard"])
        rows = showwork_site.script(CHAMBER).split('id="inputs"')[1]
        self.assertLess(rows.index("Judgment calls"), rows.index("Standard values"))

    def test_gravity_with_no_source_is_standard(self):
        sheet = Sheet("t")
        g = sheet.input("g", 9.81, "m/s^2", "Gravity", why="w")
        k = sheet.input("k", 0.3, "-", "Fudge factor", why="w")
        self.assertEqual((g.group, k.group), ("standard", "judgment"))

    def test_the_team_moves_a_value(self):
        self.save("mark", {"item": "n_H2", "trivial": True})
        self.assertIn("n_H2", self.groups()["standard"])
        self.save("mark", {"item": "n_H2", "trivial": False})
        self.assertIn("n_H2", self.groups()["judgment"])

    def test_a_flag_brings_a_standard_value_to_the_top(self):
        self.save("flag", {"item": "R", "level": "warn", "text": "Old table", "name": "Jo"})
        self.assertEqual(self.groups()["judgment"][0], "R")


class Checker(unittest.TestCase):
    def levels(self, code, template=""):
        return showwork_lint.check_text(code, template)

    def test_the_library_has_no_errors(self):
        for script_id in Run(HERE).scripts():
            found = showwork_lint.check(HERE, script_id)
            self.assertEqual([p for p in found if p["level"] == "ERROR"], [],
                             script_id)

    def test_it_names_the_line_of_a_unit_error(self):
        found = self.levels(
            "from showwork import Equation, Sheet, Source\n"
            "sheet = Sheet('x')\n"
            "a = sheet.input('a', 1, 'm', 'A', why='w')\n"
            "E = Equation('b = a * 2', 'n', Source('s', 's'))\n"
            "b = sheet.step(E, 'b', 'kg', 'B', why='w', a=a)\n")
        self.assertEqual((found[0]["level"], found[0]["line"]), ("ERROR", 5))

    def test_it_says_where_the_code_breaks(self):
        found = self.levels("from showwork import Sheet\nsheet = Sheet('x'\n")
        self.assertEqual(found[0]["level"], "ERROR")
        self.assertIn("does not run", found[0]["message"])

    def test_it_finds_math_in_plain_python(self):
        found = self.levels(
            "from showwork import Sheet\nsheet = Sheet('x')\n"
            "a = sheet.input('a', 2 * 3, 'm', 'A', why='w')\n")
        self.assertIn("plain Python", showwork_lint.in_words(found))

    def test_a_template_that_differs_is_an_error(self):
        old = HERE / "scripts" / "tutorial" / "old_charger"
        template = old.with_suffix(".audit.json").read_text()
        found = self.levels(old.with_suffix(".py").read_text(),
                            template.replace('"number": 120', '"number": 150'))
        self.assertTrue(any(p["level"] == "ERROR"
                            and "The template gives 150 W" in p["message"]
                            for p in found))


class Import(Folder):
    def test_the_scan_finds_each_thing_with_its_line(self):
        found = json.loads(showwork_site.scan("tutorial/ebike"))
        lines = found["code"].split("\n")
        kinds = {f["what"] for f in found["found"]}
        self.assertEqual(kinds, {"input", "step", "check", "figure", "answer"})
        for f in found["found"]:
            if f["what"] == "input":
                self.assertIn("sheet.input", lines[f["line"] - 1])
        self.assertIn("9 starting values", found["summary"])

    def test_the_scan_of_an_old_script_points_into_the_old_code(self):
        found = json.loads(showwork_site.scan("tutorial/old_charger"))
        lines = found["code"].split("\n")
        first = next(f for f in found["found"] if f["what"] == "input")
        self.assertTrue(lines[first["line"] - 1].startswith("battery_wh"))

    def test_the_library_has_the_old_script(self):
        kinds = {i: kind for i, _, kind in json.loads(showwork_site.library())}
        self.assertEqual(kinds["tutorial/old_charger"], "old script with a template")



class Requirements(Folder):
    """A person sets a limit on a value, typed or calculated."""

    CELLS = "t/cells"

    def setUp(self):
        super().setUp()
        (self.root / "scripts" / "t").mkdir()
        (self.root / "scripts" / "t" / "cells.py").write_text(
            'from showwork import Equation, Sheet, Source\n'
            'S = Source("Team", "The team.")\n'
            's = Sheet("Cells")\n'
            'gap = s.input("gap", 24, "mm", "Annulus gap", why="t")\n'
            'cell = s.input("cell", 3, "mm", "Cell size", why="t", bounds=(2.5, 4))\n'
            'n = s.step(Equation("n = gap / cell", "Cells that fit", S), "n", "-",\n'
            '           "Cells across", why="t", gap=gap, cell=cell)\n'
            'two = s.step(Equation("a = 2 * n", "Twice", S), "a", "-", "After",\n'
            '             why="t", n=n)\n'
            's.results(n, two)\n'
            's.show()\n')

    def need(self, item, rule, low, **more):
        fields = {"item": item, "rule": rule, "low": low, "name": "Mark", **more}
        return self.save("require", fields, script=self.CELLS)

    def sheet(self, trial=None):
        return Run(self.root, {self.CELLS: trial or {}}).load(self.CELLS)

    def test_a_typed_value_and_a_calculated_value_can_have_a_limit(self):
        self.need("gap", "max", 30)
        self.need("n", "min", 10, text="The flow needs them.")
        sheet = self.sheet()
        self.assertEqual(sheet.value("gap").status, "pass")
        self.assertEqual(sheet.value("n").status, "fail")
        self.assertEqual(showwork_site.state(sheet),
                         ("fail", "1 requirement not met"))
        verdict = showwork_page.verdict(sheet, True)
        self.assertIn("1 requirement not met.", verdict)
        self.assertIn("at most 30 mm", verdict)  # a met one is in the list too
        self.assertIn("at least 10", verdict)
        self.assertLess(verdict.index("at least 10"), verdict.index("at most 30"))
        self.assertIn("data-require>", verdict)

    def test_a_missed_limit_does_not_make_later_numbers_wrong(self):
        self.need("n", "min", 10)
        sheet = self.sheet()
        n, after = sheet.value("n"), sheet.value("a")
        self.assertFalse(n.broken)
        self.assertEqual(after.failed_upstream, [])
        self.assertNotIn("Do not use", showwork_page.verdict(sheet))
        self.assertNotIn("DO NOT USE", sheet.summary())
        self.assertIn("does not meet a requirement", sheet.summary())

    def test_each_rule_and_a_second_unit(self):
        self.need("gap", "between", 0.9, high=1, unit="inch")
        self.need("n", "equal", 8)
        self.need("a", "equal", 17, tol=5)
        self.need("cell", "equal", 3.2)
        checks = {v.symbol: v.checks[0] for v in self.sheet().values}
        self.assertTrue(checks["gap"].ok)
        self.assertEqual(checks["gap"].got, "24 mm (0.9449 inch)")
        self.assertTrue(checks["n"].ok)
        self.assertEqual(checks["n"].expected, "exactly 8")
        self.assertFalse(checks["a"].ok)  # 16 is 5.9% from 17
        self.assertFalse(checks["cell"].ok)

    def test_the_uncertain_range_can_miss_a_limit_that_passes(self):
        self.need("n", "min", 7)
        check = self.sheet().value("n").checks[0]
        self.assertTrue(check.ok)
        self.assertAlmostEqual(check.risk[0], 6)  # 24 / 4
        self.assertIn("can miss", showwork_page.check_list(self.sheet()))

    def test_each_line_of_a_requirement_has_edit_and_delete(self):
        ident = self.need("n", "min", 10)["id"]
        sheet = self.sheet()
        sheet.value("gap").checks.append(Check("A check of the script", True, "fail"))
        listed = showwork_page.check_list(sheet, True)
        self.assertIn(f'data-require-edit="{ident}" class="small" data-script="t/cells">Edit', listed)
        self.assertIn(f'data-resolve="{ident}" data-what="require"', listed)
        self.assertEqual(listed.count("rowacts"), 1)  # not on a check of the script
        self.assertNotIn("<button", showwork_page.check_list(sheet, False))
        self.assertIn(">Edit</button>", showwork_site.checks_page())

    def test_a_test_value_changes_the_result(self):
        self.need("n", "min", 8)
        self.assertEqual(self.sheet().value("n").status, "pass")
        self.assertEqual(self.sheet({"gap": 12}).value("n").status, "fail")

    def test_change_and_remove(self):
        first = self.need("n", "min", 10)
        self.need("n", "min", 6, replaces=first["id"])
        checks = self.sheet().value("n").checks
        self.assertEqual([c.expected for c in checks], ["at least 6"])
        second = checks[0].requirement["id"]
        self.save("close", {"target": second, "name": "Mark"}, script=self.CELLS)
        self.assertEqual(self.sheet().value("n").checks, [])  # the first stays gone

    def test_a_person_can_accept_a_missed_limit(self):
        self.need("n", "min", 10)
        label = self.sheet().value("n").checks[0].label
        self.save("accept", {"item": "n", "check": label, "name": "Mark",
                             "reason": "Good for a test article."}, script=self.CELLS)
        n = self.sheet().value("n")
        self.assertEqual(n.status, "accepted")
        self.assertFalse(n.leans_on_accept)  # the number was never in doubt

    def test_a_limit_stays_in_view_when_its_value_is_gone(self):
        self.need("n", "min", 10)
        path = self.root / "scripts" / "t" / "cells.py"
        path.write_text(path.read_text().replace('"n", "-",', '"m", "-",'))
        sheet = self.sheet()
        self.assertEqual(len(sheet.orphans), 1)
        self.assertEqual(showwork_site.state(sheet)[0], "fail")
        listed = showwork_page.check_list(sheet, True)
        self.assertIn("data-what=\"require\"", listed)
        self.assertIn("at least 10", listed)

    def test_bad_requests(self):
        for fields, words in (
                ({"item": "n", "rule": "min", "low": "", "name": "M"}, "number"),
                ({"item": "n", "rule": "min", "low": "inf", "name": "M"}, "number"),
                ({"item": "n", "rule": "no", "low": 1, "name": "M"}, "rule"),
                ({"item": "n", "rule": "between", "low": 5, "high": 4,
                  "name": "M"}, "smaller"),
                ({"item": "n", "rule": "equal", "low": 5, "tol": -1,
                  "name": "M"}, "negative"),
                ({"item": "gap", "rule": "min", "low": 1, "unit": "bar",
                  "name": "M"}, "unit"),
                ({"item": "n", "rule": "min", "low": 1, "name": ""}, "name")):
            with self.assertRaisesRegex(ValueError, words):
                self.save("require", fields, script=self.CELLS)

    def test_a_file_that_a_person_broke_does_not_stop_the_page(self):
        record = self.need("n", "min", 10)
        path = next((self.root / "records").rglob(f"*{record['id']}*"))
        path.write_text(path.read_text().replace('"rule": "min"', '"rule": "??"'))
        check = self.sheet().value("n").checks[0]
        self.assertFalse(check.ok)
        self.assertIn("cannot check", check.if_not)

    def test_the_checks_page_lists_every_script(self):
        self.need("n", "min", 10)
        html = showwork_site.checks_page()
        self.assertIn('data-open="t/cells"', html)
        self.assertIn("1 requirement not met", html)
        self.assertIn("checks pass.", html)
        choices = json.loads(showwork_site.require_choices(self.CELLS))
        gap = next(v for v in choices["values"] if v["symbol"] == "gap")
        self.assertIn("inch", gap["units"])
        self.assertEqual(next(v for v in choices["values"]
                              if v["symbol"] == "n")["units"], ["-"])
        self.assertEqual(len(choices["rules"]), 1)


class PageAge(unittest.TestCase):
    """The top left says when the page last changed."""

    def test_the_local_server_reports_the_newest_change(self):
        import email.utils
        import functools
        import http.server
        import threading
        import urllib.request

        import run
        handler = functools.partial(run.Handler, directory=str(HERE))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        ask = urllib.request.Request(f"http://127.0.0.1:{server.server_port}/?t=1",
                                     method="HEAD")
        with urllib.request.urlopen(ask) as reply:
            said = email.utils.parsedate_to_datetime(reply.headers["Last-Modified"])
        self.assertAlmostEqual(said.timestamp(), run.newest_change(), delta=1)
        self.assertIn('id="stamp"', (HERE / "index.html").read_text(encoding="utf-8"))


class ScriptChecks(Folder):
    """A person edits or deletes a check that the script makes."""

    MIX = "t/mix"

    def setUp(self):
        super().setUp()
        (self.root / "scripts" / "t").mkdir()
        (self.root / "scripts" / "t" / "mix.py").write_text(
            'from showwork import Equation, Sheet, Source\n'
            'S = Source("Team", "The team.")\n'
            's = Sheet("Mix")\n'
            'a = s.input("a", 2, "-", "A", why="t")\n'
            'phi = s.step(Equation("p = a * 0.7", "Ratio", S), "p", "-", "Ratio",\n'
            '             why="t", a=a)\n'
            's.check(phi, "Inside 1.3 to 1.5", 1.4, within=0.1 / 1.4, unit="-")\n'
            's.check(phi, "Same by hand", Equation("r = 0.7 * a", "Again", S),\n'
            '        within=0.001, a=a)\n'
            's.results(phi)\n'
            's.show()\n')

    def tune(self, check, what, **more):
        fields = {"item": "p", "check": check, "what": what, "name": "Mark", **more}
        return self.save("tune", fields, script=self.MIX)

    def sheet(self):
        return Run(self.root).load(self.MIX)

    def checks(self):
        return {c.label: c for c in self.sheet().value("p").checks}

    def test_each_script_check_has_edit_and_delete(self):
        listed = showwork_page.check_list(self.sheet(), True)
        self.assertEqual(listed.count("data-check-edit"), 2)
        self.assertEqual(listed.count("data-check-drop"), 2)
        self.assertIn("1.4 ±7.14%", listed)
        self.assertIn("±0.1%", listed)  # not "±0%"
        self.assertNotIn("<button", showwork_page.check_list(self.sheet()))

    def test_a_deleted_check_is_gone(self):
        self.tune("Inside 1.3 to 1.5", "remove")
        sheet = self.sheet()
        self.assertEqual(list(self.checks()), ["Same by hand"])
        page = showwork_page.verdict(sheet, True)
        self.assertIn("All 1 check passed.", page)
        for trace in ("Inside 1.3", "removed", "Restore"):
            self.assertNotIn(trace, page)
        self.assertEqual(showwork_site.state(sheet), ("pass", "All checks passed"))
        self.assertNotIn("Inside 1.3", sheet.summary())
        self.tune("Same by hand", "remove")
        self.assertIn("no checks", showwork_page.verdict(self.sheet(), True))
        self.assertEqual(showwork_site.state(self.sheet()), ("warn", "No checks"))

    def test_a_new_limit_is_a_requirement_of_the_team(self):
        self.tune("Inside 1.3 to 1.5", "edit", rule="between", low=1.5, high=1.6)
        check = self.checks()["Inside 1.3 to 1.5"]
        self.assertFalse(check.ok)
        self.assertEqual(check.expected, "1.5 to 1.6")
        sheet = self.sheet()
        self.assertFalse(sheet.value("p").broken)  # the math is still right
        self.assertEqual(showwork_site.state(sheet), ("fail", "1 requirement not met"))
        listed = showwork_page.check_list(sheet, True)
        self.assertIn("edited", listed)
        self.assertIn("data-check-edit", listed)
        card = showwork_page.check_card(check, sheet.value("p"), True)
        self.assertIn("1.4 ±7.14%", card)  # what the script says stays in view
        self.assertNotIn("data-require-edit", card)
        self.tune("Inside 1.3 to 1.5", "restore")
        self.assertTrue(self.checks()["Inside 1.3 to 1.5"].ok)

    def test_an_equation_check_keeps_its_equation(self):
        with self.assertRaisesRegex(ValueError, "allowed difference"):
            self.tune("Same by hand", "edit", rule="min", low=1)
        self.tune("Same by hand", "edit", tol=5)
        check = self.checks()["Same by hand"]
        self.assertEqual(check.within, 0.05)
        self.assertIsNotNone(check.equation)
        choices = json.loads(showwork_site.require_choices(self.MIX))["checks"]
        self.assertEqual([c["equation"] for c in choices], [False, True])

    def test_bad_requests(self):
        for check, what, more, words in (
                ("No such check", "remove", {}, "not there"),
                ("Same by hand", "edit", {"tol": -1}, "negative"),
                ("Same by hand", "burn", {}, "Pick"),
                ("Same by hand", "remove", {"name": ""}, "name")):
            with self.assertRaisesRegex(ValueError, words):
                self.tune(check, what, **more)


class CsvBase(Folder):
    """A module that the browser cannot run: a CSV file gives its numbers."""

    SCRIPT = (
        'from pathlib import Path\n'
        'import fakesolver\n'
        'from showwork import Equation, Sheet, Source\n'
        'MECH = Path(__file__).resolve().parents[4] / "mech.yaml"\n'
        'def analyze(x):\n'
        '    return {"y": fakesolver.solve(x, str(MECH))}\n'
        'sheet = Sheet("Solve")\n'
        'x = sheet.input("x", 2, "-", "X", why="t")\n'
        'r = analyze(x.si)\n'
        'y = sheet.from_code("y", r["y"] * 2, "mm", "Y", "t")\n'
        'z = sheet.step(Equation("z = y + y", "Add", Source("Team", "t")),\n'
        '               "z", "mm", "Z", why="t", y=y)\n'
        'sheet.table("More", {"y": [round(analyze(i)["y"], 2) for i in (1, 2)]})\n'
        'sheet.results(z)\n'
        'sheet.show()\n')
    CSV = "name,value,unit,source\ny,3,mm,Fake 9.1\nMore | y,3;6,,Fake 9.1\n"

    def setUp(self):
        super().setUp()
        (self.root / "scripts" / "t").mkdir()
        (self.root / "scripts" / "t" / "solve.py").write_text(self.SCRIPT)
        self.numbers = self.root / "scripts" / "t" / "solve.csv"


class CsvNumbers(CsvBase):
    def test_the_browser_gets_each_module(self):
        root = Path(__file__).resolve().parent
        listed = (root / "site" / "app.js").read_text(encoding="utf-8")
        for module in root.glob("showwork*.py"):
            self.assertIn(f"'{module.name}'", listed)

    def test_the_csv_file_gives_the_numbers(self):
        self.numbers.write_text(self.CSV)
        sheet = Run(self.root).load("t/solve")
        self.assertEqual(sheet.value("z").shown, 6)
        page = showwork_page.body(sheet, "scripts/t/solve.py", True)
        for words in ("Some numbers come from a CSV file", "Fake 9.1", "from the CSV"):
            self.assertIn(words, page)
        self.assertNotIn("fakesolver", sys.modules)

    def test_without_the_file_it_lists_the_rows(self):
        with self.assertRaisesRegex(ValueError, r"fakesolver.*rows: y \[mm\]; More \| y"):
            Run(self.root).load("t/solve")

    def test_two_missing_numbers_can_divide(self):
        (self.root / "scripts" / "t" / "solve.py").write_text(self.SCRIPT.replace(
            '"z = y + y"', '"z = y / (w - y) * w"').replace(
            'z = sheet.step', 'w = sheet.from_code("w", r["y"], "mm", "W", "t")\nz = sheet.step').replace(
            'y=y)', 'y=y, w=w)'))
        with self.assertRaisesRegex(ValueError, r"rows: y \[mm\]; w \[mm\]; More"):
            Run(self.root).load("t/solve")

    def test_a_short_file_lists_the_rest(self):
        self.numbers.write_text("name,value,unit,source\ny,3,mm,F\n")
        with self.assertRaisesRegex(ValueError, r"rows: More \| y$"):
            Run(self.root).load("t/solve")

    def test_a_wrong_unit_is_refused(self):
        self.numbers.write_text(self.CSV.replace(",mm,", ",kg,"))
        with self.assertRaisesRegex(ValueError, "It needs mm"):
            Run(self.root).load("t/solve")

    def test_both_files_upload(self):
        _, sheet = showwork_site.upload_part(
            "mine/solve", {"code": self.SCRIPT, "template": self.CSV})
        self.assertEqual(sheet.value("z").shown, 6)
        self.numbers.write_text(self.CSV)
        names = [n for n, _ in json.loads(showwork_site.download("t/solve"))]
        self.assertEqual(names, ["solve.py", "solve.csv"])


class EditedWords(Folder):
    """A click on words of a script edits them. The script file never changes."""

    MIX = "t/mix"
    SCRIPT = (
        'from showwork import Equation, Sheet, Source\n'
        'S = Source("Team run", "The run of the team.")\n'
        's = Sheet("Mix", "A small mix.")\n'
        'a = s.input("a", 2, "-", "Amount", why="We chose it.", source=S, quote="Use two.")\n'
        's.section("Ratio", "How rich is it?")\n'
        'p = s.step(Equation("p = a * 0.7", "Ratio rule", S), "p", "-", "Mix ratio",\n'
        '           why="From the amount.", a=a)\n'
        's.check(p, "Inside the band", 1.4, within=0.1, unit="-", source=S,\n'
        '        if_not="Look again.")\n'
        's.plot("Ratio at each amount", x=a, y=p, over=(1, 3))\n'
        's.results(p)\n'
        's.show()\n')

    def setUp(self):
        super().setUp()
        (self.root / "scripts" / "t").mkdir()
        self.path = self.root / "scripts" / "t" / "mix.py"
        self.path.write_text(self.SCRIPT)

    def change(self, slot, old, text, script=MIX):
        fields = {"slot": slot, "old": old, "text": text, "name": "Ana"}
        return self.save("words", fields, script=script)

    def page(self, script=MIX):
        return showwork_page.body(self.load(script), f"scripts/{script}.py", True)

    def test_each_word_of_the_script_can_be_clicked(self):
        page = self.page()
        for slot, old in (("title", "Mix"), ("subtitle", "A small mix."),
                          ("label:a", "Amount"), ("why:a", "We chose it."),
                          ("source", "Team run"), ("source", "The run of the team."),
                          ("quote", "Use two."), ("section", "Ratio"),
                          ("question", "How rich is it?"), ("eq", "Ratio rule"),
                          ("check:p", "Inside the band"), ("figure", "Ratio at each amount")):
            self.assertIn(f'data-w="{slot}" data-old="{old}"', page, slot)

    def test_an_edit_shows_and_the_original_comes_back(self):
        self.change("title", "Mix", "Fuel <mix>")
        self.change("label:p", "Mix ratio", "Phi")
        sheet = self.load(self.MIX)
        self.assertEqual((sheet.title, sheet.value("p").label), ("Fuel <mix>", "Phi"))
        page = self.page()
        self.assertIn("Fuel &lt;mix&gt;", page)
        self.assertNotIn("<mix>", page)
        self.assertNotIn("The script says: Mix ratio", page)
        self.assertEqual(self.path.read_text(), self.SCRIPT)
        self.change("title", "Mix", "")
        self.change("label:p", "Mix ratio", "Mix ratio")  # typing it again also restores
        sheet = self.load(self.MIX)
        self.assertEqual((sheet.title, sheet.value("p").label), ("Mix", "Mix ratio"))
        self.assertNotIn("edited", self.page())

    def test_keys_stay_so_that_records_still_count(self):
        sheet = self.load(self.MIX)
        v = sheet.value("a")
        self.save("signoff", {"item": "a", "name": "Ben"}, script=self.MIX)
        self.save("comment", {"item": "section:Ratio", "kind": "note", "text": "ok",
                              "name": "Ben"}, script=self.MIX)
        self.change("source", "The run of the team.", "Another text.")
        self.change("quote", "Use two.", "Use 2.")
        self.change("section", "Ratio", "The ratio")
        self.change("check:p", "Inside the band", "In the band")
        now = self.load(self.MIX)
        self.assertEqual(now.value("a").fingerprint, v.fingerprint)
        self.assertEqual([ok for _, ok in now.signoffs(now.value("a"))], [True])
        check = now.value("p").checks[0]
        self.assertEqual((check.label, check.title), ("Inside the band", "In the band"))
        self.assertEqual(now.sections[0].title, "Ratio")
        self.assertEqual(len(now.comments("section:Ratio")), 1)
        page = self.page()
        for words in ("Another text.", "Use 2.", "The ratio", "In the band"):
            self.assertIn(words, page)

    def test_an_edit_lasts_while_the_script_has_the_words(self):
        self.change("label:a", "Amount", "Fuel amount")
        self.path.write_text(self.SCRIPT.replace('"We chose it."', '"New reason."'))
        self.assertEqual(self.load(self.MIX).value("a").label, "Fuel amount")
        self.path.write_text(self.SCRIPT.replace('"Amount"', '"Charge"'))
        self.assertEqual(self.load(self.MIX).value("a").label, "Charge")

    def test_a_figure_and_a_linked_page_follow_a_new_name(self):
        (self.root / "scripts" / "t" / "next.py").write_text(
            'from showwork import Sheet\ns = Sheet("Next")\n'
            's.use("mix", "p", why="t")\ns.show()\n')
        self.change("label:p", "Mix ratio", "Phi")
        self.assertIn('"y_label": "Phi"', self.page())
        self.assertEqual(self.load("t/next").value("p").label, "Phi")
        # A click on the borrowed name edits it on the page that names it.
        self.assertIn('data-old="Mix ratio" data-script="t/mix"', self.page("t/next"))
        self.change("label:p", "Mix ratio", "Ratio in", script="t/next")
        self.assertEqual(self.load("t/next").value("p").label, "Ratio in")
        self.assertEqual(self.load(self.MIX).value("p").label, "Phi")

    def test_the_csv_source_can_be_edited(self):
        folder = self.root / "scripts" / "t"
        (folder / "solve.py").write_text(CsvNumbers.SCRIPT)
        (folder / "solve.csv").write_text(CsvNumbers.CSV)
        self.change("csv", "Fake 9.1", "Fake solver, version 9.1", script="t/solve")
        page = self.page("t/solve")
        self.assertEqual(page.count(">Fake solver, version 9.1</span>"), 2)  # banner and row

    def test_bad_requests(self):
        for slot, old, text, words in (
                ("number", "2", "3", "cannot edit"),
                ("label:zz", "x", "y", "no value"),
                ("title", "Mix", "Mix", "Nothing changed"),
                ("title", "Mix", "x" * 3000, "too long")):
            with self.assertRaisesRegex(ValueError, words):
                self.change(slot, old, text)

    def test_the_tutorial_keeps_its_words(self):
        self.assertNotIn("data-w=", showwork_site.tutorial())


class SolverMap(unittest.TestCase):
    """The map of a number comes from the lines of the script."""

    CODE = (
        'def first(a, b):\n'
        '    """Find the speed."""\n'
        '    def gap(x):\n'
        '        return x**2 - a * b\n'
        '    return brentq(gap, 0, 9)\n'
        'def second(u, gas):\n'
        '    rate = u * gas.density / 1000\n'
        '    return rate\n'
        'def both(gas, a):\n'
        '    u = first(a, 2)\n'
        '    return second(u, gas)\n'
        'total = min(p * 2 for p in (1, 2))\n')

    def test_the_chain_and_its_formulas(self):
        import showwork_map
        drawn = showwork_map.build(self.CODE, (6, 8), 0)
        self.assertEqual([name for name, _, _ in drawn["steps"]], ["first", "second"])
        _, doc, steps = drawn["steps"][0]
        self.assertEqual(doc, "Find the speed.")
        self.assertEqual(steps[0][0], "loop")
        self.assertIn("x^{2} - a", steps[0][2][0][1])
        self.assertIn(r"\rho", drawn["steps"][1][2][0][1])

    def test_a_line_with_no_function(self):
        import showwork_map
        drawn = showwork_map.build(self.CODE, (0, 0), 12)
        self.assertIn("min(p * 2", drawn["line"])
        self.assertIsNone(showwork_map.build(self.CODE, (0, 0), 0))


class OutOfDate(CsvBase):
    """A number from the CSV file turns red when a value that feeds it changes."""

    def setUp(self):
        super().setUp()
        self.numbers.write_text(self.CSV)

    def test_a_test_value_fails_what_depends_on_it(self):
        sheet = Run(self.root, {"t/solve": {"x": 5}}).load("t/solve")
        for symbol in ("y", "z"):
            self.assertTrue(showwork_page.is_bad(sheet.value(symbol)), symbol)
        page = showwork_page.body(sheet, "scripts/t/solve.py", True)
        for words in ("is out of date", 'class="step bad"', "Do not use", "(out of date)"):
            self.assertIn(words, page)

    def test_the_values_of_the_script_stay_good(self):
        sheet = Run(self.root).load("t/solve")
        self.assertFalse(showwork_page.is_bad(sheet.value("z")))

    def test_a_value_that_does_not_feed_it_stays_good(self):
        (self.root / "scripts" / "t" / "solve.py").write_text(self.SCRIPT.replace(
            'r = analyze', 'w = sheet.input("w", 1, "-", "Other", why="t")\nr = analyze'))
        sheet = Run(self.root, {"t/solve": {"w": 5}}).load("t/solve")
        self.assertFalse(showwork_page.is_bad(sheet.value("y")))

    def test_the_file_says_what_it_was_computed_with(self):
        for text in (self.CSV + "x,5,-,F\n", self.CSV.replace("Fake 9.1", "Fake at x = 5", 1)):
            self.numbers.write_text(text)
            moved = Run(self.root, {"t/solve": {"x": 5}}).load("t/solve")
            self.assertFalse(showwork_page.is_bad(moved.value("z")), text)
            self.assertTrue(showwork_page.is_bad(Run(self.root).load("t/solve").value("z")))

    def test_a_chart_of_it_is_refused(self):
        ref = Run(self.root).load("t/solve").value("x").ref
        ask = {"output": "z", "ranges": [{"ref": ref, "low": 1, "high": 3}]}
        with self.assertRaisesRegex(ValueError, "cannot compute"):
            showwork_site.sweep("t/solve", "{}", json.dumps(ask))


class YesOrNoRules(unittest.TestCase):
    """A rule that says 1 or 0 shows the two numbers and the margin."""

    def test_the_direction_comes_from_the_function(self):
        from showwork import comparison
        for choose, sign in ((lambda a, b: 1.0 if a >= b else 0.0, "at least"),
                             (lambda a, b: 1.0 if a > b else 0.0, "more than"),
                             (lambda a, b: 1.0 if a <= b else 0.0, "at most"),
                             (lambda a, b: 1.0 if a < b else 0.0, "less than")):
            self.assertEqual(showwork.COMPARE[comparison(choose, ["a", "b"])][1], sign)
        for choose in (lambda a, b: 1.0 if a >= 0.95 * b else 0.0,
                       lambda a, b: 1.0 if abs(a - b) <= 0.1 * b else 0.0,
                       lambda a, b: a + b):
            self.assertIsNone(comparison(choose, ["a", "b"]))

    def test_the_page_shows_the_numbers(self):
        sheet = showwork.Sheet("t")
        a = sheet.input("a", 11, "mm", "Fill height", why="t")
        b = sheet.input("b", 14, "mm", "Smallest height", why="t")
        rule = showwork.Rule("ok", ["a", "b"], lambda a, b: 1.0 if a >= b else 0.0,
                             "-", "1 if it fits", Source("T", "t"))
        ok = sheet.step(rule, "ok", "-", "It fits", why="t", a=a, b=b)
        sheet.check(ok, "It fits", 1, within=0, unit="-", if_not="No.")
        page = showwork_page.body(sheet, "x.py", False)
        for words in ("&lt; 14", "Needs: at least 14", "21% below the limit"):
            self.assertIn(words, page.replace("< 14", "&lt; 14"))
        self.assertNotIn("Reference: 1", page)

    def test_a_check_prints_its_numbers_not_1_or_0(self):
        sheet = showwork.Sheet("t")
        a = sheet.input("a", 19, "m/s", "Port speed", why="t")
        b = sheet.input("b", 102, "m/s", "Jet speed", why="t")
        rule = showwork.Rule("ok", ["a", "b"], lambda a, b: 1.0 if a <= b else 0.0,
                             "-", "1 if slower", Source("T", "t"))
        ok = sheet.step(rule, "ok", "-", "Slower", why="t", a=a, b=b)
        sheet.check(ok, "Slower", 1, within=0, unit="-", if_not="No.")
        self.assertEqual(ok.verdict, "19 m/s \u2264 102 m/s")
        self.assertEqual(ok.text, "19 m/s \u2264 102 m/s")
        self.assertEqual(ok.checks[0].got, "19 m/s \u2264 102 m/s")
        self.assertNotIn("met", ok.text.lower())
        page = showwork_page.body(sheet, "x.py", False)
        self.assertIn("Slower: 19 m/s \u2264 102 m/s", page)

    def test_both_sides_use_one_unit(self):
        sheet = showwork.Sheet("t")
        a = sheet.input("a", 0.6155, "mm", "Wall", why="t")
        b = sheet.input("b", 10, "thou", "Smallest wall", why="t")
        rule = showwork.Rule("ok", ["a", "b"], lambda a, b: 1.0 if a >= b else 0.0,
                             "-", "1 if thick enough", Source("T", "t"))
        ok = sheet.step(rule, "ok", "-", "Thick enough", why="t", a=a, b=b)
        self.assertEqual(ok.verdict, "0.6155 mm \u2265 0.254 mm")

    def test_the_diagram_does_not_cut_a_title(self):
        css = open("site/style.css", encoding="utf-8").read()
        self.assertNotIn("line-clamp", css)
        self.assertNotIn("ellipsis", css.split(".dbox b")[1].split("}")[0])
        html = showwork_site.diagram(show_all=True)
        heights = [int(h) for h in re.findall(r'class="dbox[^>]*height:(\d+)px', html)]
        self.assertGreater(max(heights), 66)  # a long title makes the boxes taller

    def test_a_diagram_column_never_stacks_past_the_limit(self):
        for every in (False, True):
            html = showwork_site.diagram(show_all=every)
            for band in html.split('<section class="band">')[1:]:
                lefts = {}
                for left, top in re.findall(
                        r'class="dbox[^>]*style="left:(-?\d+)px;top:(\d+)px', band):
                    lefts.setdefault(left, set()).add(top)
                self.assertLessEqual(max(len(v) for v in lefts.values()),
                                     showwork_site.MAX_STACK)

    def test_a_warning_is_yellow_and_a_failure_is_red_in_the_diagram(self):
        css = open("site/style.css", encoding="utf-8").read()
        self.assertIn(".dbox.rule.warn{border-color:var(--hot-mid);background:var(--hot-bg)", css)
        self.assertIn(".dbox.rule.fail{border-color:var(--bad-mid);background:var(--bad-bg-2)", css)
        self.assertIn(".dbox.calc{border-color:var(--info-line);background:var(--info-bg)}", css)
        html = showwork_site.diagram(show_all=True)
        self.assertIn("Warned check", html)
        # A box is red only when a check at level fail missed.
        for sid, sheet, _ in showwork_site.load_all():
            if not sheet:
                continue
            for v in sheet.values:
                if v.checks and v.status == "warn":
                    self.assertTrue(all(c.level != "fail" or c.ok or c.accepted
                                        for c in v.checks))

    def test_a_value_with_an_open_quest_has_a_bold_border_and_shows_it(self):
        css = open("site/style.css", encoding="utf-8").read()
        self.assertIn(".dbox.has-quest{border-width:4px", css)
        html = showwork_site.diagram(show_all=True)
        tips = re.findall(r'class="dbox [^"]*has-quest"[^>]*data-tip="([^"]*)"', html)
        self.assertTrue(tips)
        self.assertTrue(all("Quest: " in t for t in tips))
        for box in re.findall(r'class="dbox rule warn[^>]*><small>.*?</b>', html):
            self.assertNotIn("!", box.split("<b>")[1])
            self.assertNotIn("warned", box.lower())

    def test_the_diagram_page_can_save_a_png(self):
        self.assertIn("data-dpng", showwork_site.diagram())
        self.assertIn("data-dzip", showwork_site.diagram())
        self.assertIn("site/diagram_png.js", open("index.html", encoding="utf-8").read())
        js = open("site/diagram_png.js", encoding="utf-8").read()
        for word in ("toBlob", "image/png", "PNG_MAX_SIDE", "data-dpng", "data-dzip", "pngZip"):
            self.assertIn(word, js)

    def test_a_missed_check_prints_the_sign_that_is_true(self):
        sheet = showwork.Sheet("t")
        a = sheet.input("a", 120, "m/s", "Port speed", why="t")
        b = sheet.input("b", 102, "m/s", "Jet speed", why="t")
        rule = showwork.Rule("ok", ["a", "b"], lambda a, b: 1.0 if a <= b else 0.0,
                             "-", "1 if slower", Source("T", "t"))
        ok = sheet.step(rule, "ok", "-", "Slower", why="t", a=a, b=b)
        self.assertEqual(ok.verdict, "120 m/s > 102 m/s")

    def test_a_rule_can_say_its_own_numbers_or_its_part(self):
        sheet = showwork.Sheet("t")
        ring = sheet.input("ring", 154, "-", "Ring", why="t")
        fit = sheet.input("fit", 1, "-", "Fit flag", why="t")

        def said(u, met):
            return f"AS568-{int(u['ring'].shown):03d} {'fits' if met else 'does not fit'}"

        rule = showwork.Rule("ok", ["fit", "ring"], lambda fit, ring: 1.0 if fit else 0.0,
                             "-", "1 if a ring fits", Source("T", "t"), said=said)
        ok = sheet.step(rule, "ok", "-", "A ring fits", why="t", fit=fit, ring=ring)
        sheet.check(ok, "A ring fits", 1, within=0, unit="-", if_not="No.")
        self.assertEqual(ok.text, "AS568-154 fits")
        page = showwork_page.body(sheet, "x.py", False)
        self.assertIn("A ring fits: AS568-154 fits", page)
        self.assertNotIn("1 (", page)

    def test_the_real_checks_print_numbers(self):
        for sid in ("rde/rde_assembly", "rde/rde_sizing", "rde/rde_acoustics"):
            sheet = showwork_site.load(sid)
            for v, c in sheet.every_check():
                if c.expected.strip() == "1":
                    self.assertIsNotNone(c.verdict, (sid, c.label))
                    self.assertNotRegex(c.got, r"^[01]( \(|$)", (sid, c.label))


class MapHidesArchived(unittest.TestCase):
    def test_an_archived_page_leaves_the_map(self):
        from unittest import mock
        run = showwork_site.new_run()
        gone = [i for i, sheet, _ in showwork_site.load_all() if sheet][-1]
        real = type(run).status_of
        def status_of(self, script_id):
            return {"state": "archived"} if script_id == gone else real(self, script_id)
        self.assertIn(f'href="#/s/{gone}"', showwork_site.chain_map())
        with mock.patch.object(type(run), "status_of", status_of):
            found = showwork_site.load_all()
            used = any(v.link and v.link.sheet.id == gone for _, s, _ in found if s for v in s.inputs)
            self.assertEqual(f'href="#/s/{gone}"' in showwork_site.chain_map(), used)

class RdeLinkLinter(unittest.TestCase):
    def test_a_missing_value_is_an_error_before_the_import(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "rde_lint", Path(__file__).parent / "scripts" / "rde" / "_lint.py")
        linter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(linter)
        head = ('from showwork import Sheet, Source\n'
                'sheet = Sheet("T", "q?")\n'
                'S = Source("s", "s")\n')
        with tempfile.TemporaryDirectory() as folder:
            rde = Path(folder) / "scripts" / "rde"
            rde.mkdir(parents=True)
            (rde / "a.py").write_text(
                head + 'x = sheet.input("x", 1, "m", "X", why="w")\n')
            (rde / "b.py").write_text(head + 'x = sheet.use("a", "x", why="w")\n')
            self.assertEqual(linter.lint(folder), ([], []))
            (rde / "b.py").write_text(head + 'L = sheet.use("a", "L_c", why="w")\n')
            errors, _ = linter.lint(folder)
            self.assertEqual(len(errors), 1)
            self.assertIn("L_c", errors[0])


class SourceFiles(unittest.TestCase):
    def test_each_file_and_quote_of_the_repo_checks_out(self):
        import shutil
        import showwork_lint
        try:
            import pypdf  # noqa: F401
        except ImportError:
            if not shutil.which("pdftotext"):
                self.skipTest("no PDF reader: pip install pypdf")
        self.assertEqual(showwork_lint.check_sources(Path(__file__).parent), [])

    def test_a_missing_file_and_a_wrong_quote_fail(self):
        import showwork_lint
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "scripts").mkdir()
            (Path(folder) / "sources").mkdir()
            (Path(folder) / "sources" / "run.out").write_text("DET VEL,M/SEC   2299.8\n")
            (Path(folder) / "scripts" / "a.py").write_text(
                'A = Source("a", "a", file="sources/run.out")\n'
                'B = Source("b", "b", file="sources/gone.pdf")\n'
                'sheet.input("x", 1, "m", "X", "w", source=A, quote="DET VEL,M/SEC 2299.8")\n'
                'sheet.input("y", 1, "m", "Y", "w", source=A, quote="DET VEL 9999")\n')
            errors = showwork_lint.check_sources(folder)
        self.assertEqual(len(errors), 2)
        self.assertIn("gone.pdf", errors[0])
        self.assertIn("9999", errors[1])

    def test_the_open_link_goes_to_the_viewer_with_the_quote(self):
        source = showwork.Source("s", "s", url="https://example.org",
                                 file="sources/a.pdf")
        line = showwork_page.source_line(source, web=True, quote="a & b")
        self.assertIn('href="#/source/a.pdf?q=a%20%26%20b"', line)
        self.assertIn("original site", line)


class ORingGrooves(unittest.TestCase):
    """Each groove fits the ring that goes in it (Parker Design Chart 4-3)."""

    def setUp(self):
        self.sheet = showwork_site.load("rde/rde_assembly")
        self.cad = {name: (v, meaning) for name, v, _, meaning in self.sheet.fusion}
        self.mm = {v.symbol: v.si * 1e3 for v in self.sheet.values if v.symbol.startswith("cs_")}

    def test_each_groove_depth_fits_its_ring(self):
        for name, ring, low, high in (("groove_depth", "cs_mid", .19, .32),
                                      ("groove_depth_end", "cs_end", .20, .30),
                                      ("seal_tube_depth", "cs_end", .20, .30)):
            squeeze = (self.mm[ring] - self.cad[name][0].si * 1e3) / self.mm[ring]
            self.assertTrue(low <= squeeze <= high, (name, squeeze))

    def test_each_groove_dimension_has_a_tolerance(self):
        for name, (_, meaning) in self.cad.items():
            if name.startswith(("seal_", "groove_depth")):
                self.assertRegex(meaning, "Tolerance|Reference: width", name)

    def test_the_mockup_gives_each_ring_its_own_depth(self):
        text = (HERE / "cad" / "rde_mockup.py").read_text()
        self.assertIn('g_depth = {"in": dim["groove_depth_end"], "mid": dim["groove_depth"],', text)


if __name__ == "__main__":
    unittest.main()


class OriginLinks(unittest.TestCase):
    """A value names the script, table or CSV file that it comes from, and links there."""

    def test_a_linked_value_opens_the_value_in_its_script(self):
        html = showwork_page.script_link(types.SimpleNamespace(id="a/b", title="Other"), "v3", True)
        self.assertEqual(html, '<a href="#/s/a/b?go=v3">Other</a>')

    def test_a_csv_value_opens_its_row(self):
        sheet = types.SimpleNamespace(id="a/b", saved=True, csv={"P1": ("15.0", "bar", "x")})
        v = types.SimpleNamespace(symbol="P1", saved=True, sheet=sheet)
        html = showwork_page.csv_link(v, True)
        self.assertIn('href="#/source/scripts/a/b.csv?q=P1%2C15.0%2Cbar"', html)
        self.assertIn(">b.csv<", html)


class RealTrades(unittest.TestCase):
    """The saved trades of the team, against the real scripts."""

    def test_every_script_value_in_a_saved_trade_is_still_there(self):
        records = [r for r in showwork.read_records(HERE / "records") if not r.get("script")]
        offered = {(sid, row[0]) for sid, _, rows in json.loads(
            showwork_site.trade_choices()) for row in rows}
        refs = [c["ref"] for tr in trade_list.trades(records) for row in tr["rows"]
                for c in row["cells"] if "ref" in c]
        self.assertTrue(refs)
        for ref in refs:
            script, _, symbol = ref.partition(":")
            self.assertIn((script, symbol), offered, ref)
        # The drop rows of the fuel trade come from the atomization script.
        self.assertTrue(any(r.startswith("rde/rde_atomization:") for r in refs))


class DesignFile(unittest.TestCase):
    """scripts/design.json and the freezes of the team, against the real scripts."""

    @classmethod
    def setUpClass(cls):
        cls.official = showwork_site.new_run()

    def test_each_ref_is_one_real_value_that_is_not_borrowed(self):
        seen = set()
        for name, values, checks in showwork_design.read_config(HERE):
            for sid, symbol in values + checks:
                ref = f"{sid}:{symbol}"
                self.assertNotIn(ref, seen, f"{ref} is there two times")
                seen.add(ref)
                v = self.official.load(sid).value(symbol)  # raises if it is not there
                self.assertIsNone(v.link, f"{ref} is a copy. Name the script that computes it.")
            for sid, symbol in checks:
                v = self.official.load(sid).value(symbol)
                self.assertTrue(v.verdict or v.checks, f"{sid}:{symbol} has no check")

    def test_a_group_lists_only_what_a_person_decides(self):
        for name, values, _ in showwork_design.read_config(HERE):
            for sid, symbol in values:
                v = self.official.load(sid).value(symbol)
                self.assertTrue(showwork_design.is_part(v) or not (v.equation or v.code),
                                f"{sid}:{symbol} in {name} is computed")
        page = showwork_site.design()
        derived = showwork_design.read_derived(HERE)
        self.assertTrue(derived)
        for sid, symbol in derived:
            self.official.load(sid).value(symbol)  # raises if it is not there
            self.assertNotIn(f"<code>{symbol}</code>", page)
        self.assertIn("AS568-050", page)

    def test_no_frozen_number_moved(self):
        self.assertEqual([f"{r['script']}:{r['item']} was frozen at {r.get('shown')}"
                          for r in showwork_design.moved(self.official)], [])

    def test_each_trade_link_points_to_a_real_trade_and_value(self):
        records = [r for r in self.official.records if r["script"] == ""]
        trades = {t["key"] for t in trade_list.trades(records)}
        links = showwork_design.read_links(HERE)
        self.assertTrue(links)
        for key, refs in links:
            self.assertIn(key, trades, "design.json names a trade that is not there")
            for sid, symbol in refs:
                self.assertIsNone(self.official.load(sid).value(symbol).link)

    def test_before_we_order_has_each_cut_dimension(self):
        cuts = len(self.official.load("rde/rde_assembly").fusion)
        page = showwork_site.design()
        self.assertEqual(page.count('data-group="Before we order"'), cuts)
        self.assertIn(f"{cuts} cut dimensions", page)

    def test_the_browser_gets_the_group_file(self):
        store = (HERE / "site" / "store.js").read_text(encoding="utf-8")
        rule = re.search(r"const REPO_FILE = /(.*)/;", store).group(1).replace(r"\/", "/")
        self.assertRegex("scripts/design.json", rule)


class Design(unittest.TestCase):
    """Freezes and states, on two small scripts: b borrows a number of a."""

    A = ('from showwork import Equation, Sheet, Source\n'
         'sheet = Sheet("Page A")\n'
         'sheet.require_sources()\n'
         'k = sheet.input("k", 2, "-", "Factor", why="t")\n'
         'w = sheet.input("w", 3, "mm", "Width", why="t")\n'
         't = sheet.input("t", 5, "mm", "Thickness", why="t")\n'
         'd = sheet.step(Equation("d = k * w", "Size", Source("Team", "t")),\n'
         '               "d", "mm", "Diameter", why="t", k=k, w=w)\n'
         'sheet.results(d)\n'
         'sheet.fusion = [("part_d", d, "mm", "Part diameter")]\n'
         'sheet.show()\n')
    B = ('from showwork import Equation, Sheet, Source\n'
         'sheet = Sheet("Page B")\n'
         'd = sheet.use("a", "d", why="t")\n'
         'h = sheet.step(Equation("h = d / 2", "Half", Source("Team", "t")),\n'
         '               "h", "mm", "Half", why="t", d=d)\n'
         'sheet.results(h)\n'
         'sheet.show()\n')
    GROUPS = {"prefix": "t/", "groups": [
        {"name": "Size", "values": ["a:w", "a:d", "b:h"], "checks": []}]}

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "scripts" / "t").mkdir(parents=True)
        (self.root / "scripts" / "t" / "a.py").write_text(self.A)
        (self.root / "scripts" / "t" / "b.py").write_text(self.B)
        (self.root / "scripts" / "design.json").write_text(json.dumps(self.GROUPS))
        before = showwork_site.ROOT
        showwork_site.ROOT = self.root
        self.addCleanup(setattr, showwork_site, "ROOT", before)

    def keep(self, file):
        path = self.root / file["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(file["content"])
        return file["record"]

    def save(self, kind, fields, trial=None, script="t/a"):
        return self.keep(json.loads(showwork_site.new_record(
            kind, script, json.dumps(fields), json.dumps(trial or {}))))

    def freeze(self, item, script="t/a", **more):
        return self.save("freeze", {"item": item, "name": "Mark", **more}, script=script)

    def replace(self, **numbers):
        return self.save("version", {"name": "Mark", "reason": "t"}, {"t/a": numbers})

    def states(self):
        """{symbol: state} of the rows of the page."""
        page = showwork_site.design()
        return {ref.split(":")[1]: state for ref, state in
                re.findall(r'<tr class="dz-row" data-ref="([^"]+)".*?data-state="(\w+)"', page)}

    def test_only_a_person_freezes(self):
        for name, words in (("", "name"), ("Claude", "AI")):
            with self.assertRaisesRegex(ValueError, words):
                self.freeze("w", name=name)
        with self.assertRaisesRegex(ValueError, "computes it"):
            self.freeze("d", script="t/b")  # a copy
        with self.assertRaisesRegex(ValueError, "Reload"):
            self.freeze("w", seen="4 mm")

    def test_a_number_that_is_not_verified_is_open(self):
        self.assertEqual(self.states(), {"w": "open", "d": "open", "h": "open",
                                         "k": "open", "t": "open"})

    def test_a_freeze_holds_the_numbers_behind_it(self):
        self.freeze("d")
        states = self.states()
        self.assertEqual((states["d"], states["w"], states["h"]), ("frozen", "held", "open"))
        page = showwork_site.design()
        self.assertIn("Held by frozen Diameter", page)
        self.assertIn("1/3 frozen", page)
        self.assertIn('<em class="tag warn">not verified</em>', page)
        self.assertEqual(self.load().signoffs(self.load().value("d")), [])  # no sign-off

    def load(self):
        return Run(self.root).load("t/a")

    def test_the_newest_freeze_counts_and_a_close_ends_it(self):
        self.freeze("w")
        newest = self.freeze("w", note="again")
        self.save("close", {"name": "Mark", "target": newest["id"]})
        self.assertEqual(showwork_design.freezes(Run(self.root).records), {})
        self.assertEqual(self.states()["w"], "open")  # the older one does not come back
        self.assertIn("Unfrozen.", showwork_site.design())

    def test_a_frozen_number_cannot_be_replaced(self):
        self.freeze("d")
        for change in ({"w": 4}, {"k": 3}):  # both move the diameter
            with self.assertRaisesRegex(ValueError, "Diameter.*Unfreeze"):
                self.replace(**change)
        self.replace(t=6)  # it does not reach a frozen number
        self.assertEqual(self.states()["d"], "frozen")  # the freeze stays
        self.assertEqual(showwork_site.design_moved(), 0)

    def test_a_script_that_moves_a_frozen_number_shows(self):
        self.freeze("d")
        path = self.root / "scripts" / "t" / "a.py"
        path.write_text(path.read_text().replace('"w", 3', '"w", 4'))
        self.assertEqual(showwork_site.design_moved(), 1)
        self.assertEqual(self.states()["d"], "moved")
        page = showwork_site.design()
        self.assertIn("Moved after freeze", page)
        self.assertIn("frozen at 6 mm", page)

    def test_many_values_go_in_one_file(self):
        items = [{"script": "t/a", "item": "w", "seen": "3 mm"},
                 {"script": "t/a", "item": "t", "seen": "5 mm"}]
        file = json.loads(showwork_site.freeze_batch(json.dumps(items), json.dumps({"name": "Mark"})))
        self.assertTrue(file["path"].startswith("records/inbox/"))
        self.keep(file)
        self.assertEqual(sorted(s for _, s in showwork_design.freezes(Run(self.root).records)),
                         ["t", "w"])
        items[0]["seen"] = "9 mm"
        with self.assertRaisesRegex(ValueError, "Reload"):
            showwork_site.freeze_batch(json.dumps(items), json.dumps({"name": "Mark"}))

    def test_a_limit_on_a_copy_shows_with_its_owner(self):
        self.save("require", {"item": "d", "rule": "max", "low": "1", "unit": "mm",
                              "name": "Mark", "text": "Too big for the tube"}, script="t/b")
        group = showwork_site.design().split('id="dz-group-0"')[1].split("</details>")[0]
        self.assertIn("Too big for the tube", group)
        self.assertIn("1 fail</span>", showwork_site.design())
        self.assertIn("Fails now", showwork_site.design())

    def row(self, symbol):
        return showwork_site.design().split(f'data-ref="t/a:{symbol}"')[1].split("</tr>")[0]

    def more(self, symbol):
        """Level 3 of a value."""
        return showwork_site.design().split(f'id="dz-more-t-a-{symbol}"')[1].split("</tr>")[0]

    def test_the_history_is_of_one_value_and_owns_up_to_a_gap(self):
        self.replace(w=4)
        self.assertIn("3 mm → 4 mm", self.more("w"))
        self.assertNotIn("change not recorded", self.more("w"))
        self.assertNotIn("3 mm → 4 mm", self.more("d"))  # it is the history of w only
        path = self.root / "scripts" / "t" / "a.py"
        path.write_text(path.read_text().replace('"w", 3', '"w", 5'))
        self.assertIn("Now 5 mm, change not recorded.", self.more("w"))

    def test_try_a_new_value_is_for_starting_values(self):
        self.assertIn('data-dz-try="t/a:w"', self.more("w"))
        self.assertNotIn("data-dz-try", self.more("d"))
        self.assertIn("Open its script", self.more("d"))

    def test_an_open_trade_keeps_its_value_open(self):
        config = {**self.GROUPS, "trades": [{"key": "20260101-000000-aaaa", "values": ["a:w"]}]}
        (self.root / "scripts" / "design.json").write_text(json.dumps(config))
        trade = {"type": "trade", "id": "20260101-000000-aaaa", "script": "", "date": "2026-01-01",
                 "name": "Mark", "title": "Width: 3 or 4", "options": ["3", "4"], "rows": [],
                 "winner": None}
        path = self.root / "records" / "general" / "20260101-000000-aaaa-trade.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(trade))
        self.save("signoff", {"item": "w", "name": "Mark"})
        self.assertEqual(self.states()["w"], "open")
        self.assertIn("Trade open: Width", self.row("w"))
        path.write_text(json.dumps({**trade, "winner": 0}))
        self.assertEqual(self.states()["w"], "flexible")

    def test_sign_off_is_offered_where_it_clears_the_mark(self):
        self.assertIn("data-dz-sign", self.row("w"))
        self.assertNotIn("data-dz-sign", self.row("d"))  # a computed value
        self.assertNotIn("No source.", self.more("w"))  # "Not verified" says it
        self.save("signoff", {"item": "w", "name": "Mark"})
        self.assertNotIn("data-dz-sign", self.row("w"))
        self.assertIn("Signed off at 3 mm.", self.more("w"))

    def test_before_we_order_counts_the_cut_dimensions(self):
        self.assertIn("1 cut dimension · 0 frozen · 1 to settle", showwork_site.design())
        self.freeze("d")
        self.assertIn("1 cut dimension · 1 frozen · 0 to settle", showwork_site.design())

    def test_the_checks_of_a_group_count_by_level(self):
        def check(level):
            return types.SimpleNamespace(ok=False, accepted=None, level=level)

        self.assertEqual(showwork_design.verdict_words([check("fail")] + [check("warn")] * 3),
                         ("bad", "1 fail, 3 warn"))

    def test_a_number_in_a_record_compares_by_value(self):
        w = self.load().value("w")
        self.assertTrue(showwork_design.same_number("3 mm (0.118 in)", w))
        self.assertTrue(showwork_design.same_number("0.3 cm", w))
        self.assertFalse(showwork_design.same_number("2.2098 mm", w))

    def test_the_cad_table_locks_a_frozen_row(self):
        self.assertNotIn("dz-lock", showwork_site.cad_table())
        self.freeze("w")
        self.assertIn('aria-label="Frozen by Mark', showwork_site.cad_table())


class Themes(unittest.TestCase):
    """The light theme and the dark sepia theme of site/style.css."""

    def setUp(self):
        css = (HERE / "site" / "style.css").read_text(encoding="utf-8")
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        light, rest = css.split(":root{", 1)[1].split("}", 1)
        dark, self.rules = rest.split(':root[data-theme="dark"]{', 1)[1].split("}", 1)
        self.light, self.dark = (dict(re.findall(r"--([\w-]+):([^;]+);", block))
                                 for block in (light, dark))

    @staticmethod
    def contrast(a, b):
        def light(color):
            h = color[1:] if len(color) == 7 else "".join(c * 2 for c in color[1:])
            parts = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            parts = [p / 12.92 if p <= .03928 else ((p + .055) / 1.055) ** 2.4 for p in parts]
            return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]
        high, low = sorted((light(a), light(b)), reverse=True)
        return (high + .05) / (low + .05)

    def test_each_color_has_a_name_and_a_value_in_both_themes(self):
        self.assertEqual(set(self.light), set(self.dark))
        used = set(re.findall(r"var\(--([\w-]+)\)", self.rules))
        for name in ("chart.js", "plot3d.js"):
            js = (HERE / "site" / name).read_text(encoding="utf-8")
            self.assertEqual(re.findall(r"'#[0-9a-fA-F]{3,8}'", js), [], name)
            used |= set(re.findall(r"var\(--([\w-]+)\)", js))
        self.assertEqual(used - set(self.light), set())
        self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b(?=[^{}]*\})|rgba?\([^)]*\)", self.rules), [],
                         "Give this color a name at the top of style.css, with a dark value.")

    def test_the_dark_theme_can_be_read(self):
        for text in ["ink", "link", "ok-ink", "warn-ink", "bad-ink", "info-ink"] + [
                f"ink-{n}" for n in range(2, 9)]:
            for back in ("page", "card", "float", "well", "wash"):
                self.assertGreaterEqual(self.contrast(self.dark[text], self.dark[back]), 4.5,
                                        f"{text} on {back}")
        for text, back in [("ok-ink", "ok-bg"), ("warn-ink", "warn-bg"), ("bad-ink", "bad-bg"),
                           ("info-ink", "info-bg"), ("fudge-ink", "fudge-bg"), ("ink", "hot-bg"),
                           ("ink", "alert-bg"), ("on-solid", "solid"), ("on-mark", "mark"),
                           ("tip-ink-3", "tip-bg"), ("tip-warn", "tip-bg"), ("tip-ok", "tip-bg"),
                           ("tip-bad", "tip-bg"), ("tip-link", "tip-bg")]:
            self.assertGreaterEqual(self.contrast(self.dark[text], self.dark[back]), 4.5,
                                    f"{text} on {back}")

    def test_the_dark_theme_is_sepia(self):
        for name in ("page", "card", "float", "well", "wash", "hover", "fill", "ink", "ink-5", "line-4"):
            red, green, blue = (int(self.dark[name][i:i + 2], 16) for i in (1, 3, 5))
            self.assertTrue(red > green > blue, name)

    def test_the_theme_is_set_before_the_page_shows(self):
        page = (HERE / "index.html").read_text(encoding="utf-8")
        self.assertLess(page.index("site/theme.js"), page.index("site/style.css"))
        self.assertIn('id="theme"', page)
        # A picture for a report has the light colors, in both themes.
        self.assertIn("theme.inLight", (HERE / "site" / "diagram_png.js").read_text(encoding="utf-8"))
