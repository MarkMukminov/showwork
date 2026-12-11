"""Run:  python3 test_showwork.py"""
import json
import math
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import showwork_page  # noqa: E402
import showwork_site  # noqa: E402
from showwork import Equation, Run, Sheet, Source, parse_unit  # noqa: E402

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
                        ignore=shutil.ignore_patterns("__pycache__"))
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

    def test_no_signoff_in_test_mode(self):
        self.save("signoff", {"item": "T_0", "name": "Ana"})
        page = showwork_site.script(
            CHAMBER, json.dumps({CHAMBER: {"T_0": 350}}))
        self.assertIn("No sign-off in test mode", page)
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
        self.assertIn("RDE combustion chamber sizing", home)
        self.assertIn("ZeroDivisionError", showwork_site.chain_map())

    def test_a_loop_between_scripts_is_refused(self):
        for a, b in (("one", "two"), ("two", "one")):
            (self.root / f"scripts/{a}.py").write_text(
                "from showwork import Sheet\n"
                f"s = Sheet('{a}')\ns.use('{b}', 'x', why='w')\n")
        with self.assertRaisesRegex(ValueError, "in a loop"):
            self.load("one")

    def test_sweep(self):
        ask = {"output": "m_burn",
               "ranges": [{"ref": f"{BURN}:t_burn", "low": 1, "high": 3}]}
        found = json.loads(showwork_site.sweep(BURN, "{}", json.dumps(ask)))
        line = found["charts"][0]["series"][0]["y"]
        self.assertAlmostEqual(line[-1] / line[0], 3)
        self.assertTrue(found["bad"])

    def test_sweep_of_two_inputs_in_an_earlier_script(self):
        ask = {"output": "m_burn", "together": True, "ranges": [
            {"ref": f"{CHAMBER}:T_0", "low": 250, "high": 350},
            {"ref": f"{CHAMBER}:p_0", "low": 100, "high": 400}]}
        found = json.loads(showwork_site.sweep(BURN, "{}", json.dumps(ask)))
        lines = [s["y"] for s in found["charts"][0]["series"]]
        self.assertEqual(len(lines), 4)
        # Mass flow goes as pressure, so the top line is 4 times the bottom one.
        self.assertAlmostEqual(lines[-1][0] / lines[0][0], 4)

    def test_sweep_refuses_a_backward_range(self):
        ask = {"output": "m_burn",
               "ranges": [{"ref": f"{BURN}:t_burn", "low": 3, "high": 1}]}
        with self.assertRaisesRegex(ValueError, "below"):
            showwork_site.sweep(BURN, "{}", json.dumps(ask))


if __name__ == "__main__":
    unittest.main()
