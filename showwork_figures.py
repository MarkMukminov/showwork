"""Figures and tables that a script can show on its page.

Two kinds of figure:
- Traced: you name values of the sheet. The equations on the page draw the
  curve, so the figure cannot disagree with the math.
- From the code: you give lists of numbers, for example from a simulation.
  The page says that showwork did not check them.

A figure that a script draws with matplotlib also shows on the page.
"""
import base64
import io
import math
import sys

MOST_POINTS = 600  # a longer list is thinned, so that the page stays fast
MOST_GRID = 50     # per side of a surface


def _is_value(x):
    return hasattr(x, "si") and hasattr(x, "unit_text")


def _number(x):
    """A float, or None where there is no real number."""
    if _is_value(x):
        x = x.shown
    try:
        x = float(x)
    except (TypeError, ValueError, OverflowError):
        return None
    return x if math.isfinite(x) else None


def _numbers(values, what, length=None):
    if isinstance(values, (str, bytes)) or not hasattr(values, "__len__"):
        raise ValueError(f"{what}: give a list of numbers.")
    out = [_number(v) for v in values]
    if length is not None and len(out) != length:
        raise ValueError(f"{what} has {len(out)} numbers. It needs {length}.")
    if len(out) < 2:
        raise ValueError(f"{what} needs at least 2 numbers.")
    return out


def _spaced(low, high, count):
    low, high = float(low), float(high)
    if not low < high:
        raise ValueError("In over=(low, high), low must be below high.")
    return [low + (high - low) * i / (count - 1) for i in range(count)]


def _keep(count, most=MOST_POINTS):
    """The positions to keep, so that at most `most` stay."""
    step = max(1, math.ceil(count / most))
    keep = list(range(0, count, step))
    if keep and keep[-1] != count - 1:
        keep.append(count - 1)
    return keep


class Figures:
    """The part of Sheet that makes figures. A script calls these."""

    def at(self, value, changes):
        """The number of a value with some inputs changed. None if no answer.

        changes: {Value: number, in the unit of that value}
        """
        from showwork import parse_unit
        try:
            si = {v: x * parse_unit(v.unit)[0] for v, x in changes.items()}
            y = self.recompute(si)(value) / parse_unit(value.unit)[0]
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            return None
        return y if isinstance(y, (int, float)) and math.isfinite(y) else None

    def _need_movable(self, title, values):
        stuck = [v.label for v in values if not self.movable(v)]
        if stuck:
            raise ValueError(f"'{title}': {stuck[0]} uses a number from old "
                             "code, so the equations cannot move it.")

    def _add(self, kind, title, note, line, **data):
        self.figures.append({"kind": kind, "title": str(title),
                             "note": str(note), "line": line, **data})

    def plot(self, title, x, y, over=None, x_label="", y_label="", note="",
             dots=False):
        """A 2D chart.

        Traced:
            sheet.plot("Range at each speed", x=v, y=d, over=(10, 35))
        From the code:
            sheet.plot("The fall", x=times, y={"Speed": speeds},
                       x_label="Time (s)", y_label="Speed (m/s)")
        """
        line = sys._getframe(1).f_lineno
        if _is_value(x):
            ys = list(y) if isinstance(y, (list, tuple)) else [y]
            if not ys or not all(map(_is_value, ys)):
                raise ValueError(f"plot '{title}': y must be a value of the sheet.")
            if len({v.unit for v in ys}) > 1:
                raise ValueError(f"plot '{title}': one chart can have one unit.")
            if not over:
                raise ValueError(f"plot '{title}': add over=(low, high) for x.")
            self._need_movable(title, ys)
            xs = _spaced(over[0], over[1], 41)
            self._add(
                "line", title, note, line, traced=True, dots=dots, x=xs,
                series=[{"name": v.label, "y": [self.at(v, {x: p}) for p in xs]}
                        for v in ys],
                x_label=x_label or x.label, x_unit=x.unit_text, x_now=x.shown,
                y_label=y_label or ys[0].label, y_unit=ys[0].unit_text)
            return
        xs = _numbers(x, "x")
        named = y if isinstance(y, dict) else {y_label or "y": y}
        series = [(str(name), _numbers(values, str(name), len(xs)))
                  for name, values in named.items()]
        keep = _keep(len(xs))
        self._add(
            "line", title, note, line, traced=False, dots=dots,
            x=[xs[i] for i in keep],
            series=[{"name": n, "y": [v[i] for i in keep]} for n, v in series],
            x_label=x_label or "x", x_unit="", x_now=None,
            y_label=y_label or (series[0][0] if len(series) == 1 else "y"),
            y_unit="")

    def surface(self, title, x, y, z, over=None, x_label="", y_label="",
                z_label="", note=""):
        """A 3D surface.

        Traced:
            sheet.surface("Range", x=v, y=m, z=d, over=((10, 35), (60, 130)))
        From the code:
            x and y are lists, and z[j][i] belongs to y[j] and x[i].
        """
        line = sys._getframe(1).f_lineno
        if _is_value(x):
            if not (_is_value(y) and _is_value(z)) or x is y:
                raise ValueError(f"surface '{title}': give two different inputs "
                                 "as x and y, and a value as z.")
            if not over:
                raise ValueError(f"surface '{title}': add over=((x low, x high), "
                                 "(y low, y high)).")
            self._need_movable(title, [z])
            xs = _spaced(over[0][0], over[0][1], 25)
            ys = _spaced(over[1][0], over[1][1], 25)
            zs = [[self.at(z, {x: i, y: j}) for i in xs] for j in ys]
            self._add(
                "surface", title, note, line, traced=True, x=xs, y=ys, z=zs,
                x_label=x_label or x.label, x_unit=x.unit_text,
                y_label=y_label or y.label, y_unit=y.unit_text,
                z_label=z_label or z.label, z_unit=z.unit_text)
            return
        xs, ys = _numbers(x, "x"), _numbers(y, "y")
        if not hasattr(z, "__len__") or len(z) != len(ys):
            raise ValueError(f"surface '{title}': z needs one row for each y.")
        zs = [_numbers(row, "a row of z", len(xs)) for row in z]
        kx, ky = _keep(len(xs), MOST_GRID), _keep(len(ys), MOST_GRID)
        self._add(
            "surface", title, note, line, traced=False,
            x=[xs[i] for i in kx], y=[ys[j] for j in ky],
            z=[[zs[j][i] for i in kx] for j in ky],
            x_label=x_label or "x", x_unit="", y_label=y_label or "y", y_unit="",
            z_label=z_label or "z", z_unit="")

    def path3d(self, title, x, y, z, x_label="x", y_label="y", z_label="z",
               note="", dots=False):
        """A line, or dots, in 3D. For example the path of a rocket."""
        line = sys._getframe(1).f_lineno
        xs = _numbers(x, "x")
        ys, zs = _numbers(y, "y", len(xs)), _numbers(z, "z", len(xs))
        keep = _keep(len(xs))
        self._add(
            "path3d", title, note, line, traced=False, dots=dots,
            x=[xs[i] for i in keep], y=[ys[i] for i in keep],
            z=[zs[i] for i in keep], x_label=x_label, x_unit="",
            y_label=y_label, y_unit="", z_label=z_label, z_unit="")

    def _from_csv(self, title, columns):
        """Take each column that needs a missing module from the CSV file."""
        import showwork_values
        found, complete = {}, True
        for name, values in columns.items():
            key = f"{title} | {name}"
            if key in self.csv:
                values = [showwork_values.number(key, x)
                          for x in self.csv[key][0].split(";")]
                self.saved = True
            elif isinstance(values, showwork_values.Missing) or any(
                    isinstance(x, showwork_values.Missing) for x in values):
                self.csv_needed.append(key)
                complete = False
            found[name] = values
        return found if complete else None

    def table(self, title, columns=None, x=None, y=None, at=None, note=""):
        """A table.

        Traced:
            sheet.table("Common speeds", x=v, y=[d, P], at=[10, 20, 30])
        From the code:
            sheet.table("The fall", {"Time (s)": times, "Speed (m/s)": speeds})
        """
        line = sys._getframe(1).f_lineno
        traced = x is not None
        if traced:
            ys = list(y) if isinstance(y, (list, tuple)) else [y]
            if not _is_value(x) or not all(map(_is_value, ys)) or not at:
                raise ValueError(f"table '{title}': give x=input, y=[values], "
                                 "and at=[numbers for x].")

            def head(v):
                return f"{v.label} ({v.unit_text})" if v.unit_text else v.label

            self._need_movable(title, ys)
            columns = {head(x): list(at)}
            for v in ys:
                columns[head(v)] = [self.at(v, {x: p}) for p in at]
        if not isinstance(columns, dict) or not columns:
            raise ValueError(f"table '{title}': give {{'Name': [numbers]}}.")
        taken = 0
        if getattr(self, "csv", None) is not None:
            taken = sum(f"{title} | {name}" in self.csv for name in columns)
            columns = self._from_csv(title, columns)
            if columns is None:
                return
        data = {str(name): list(values) for name, values in columns.items()}
        lengths = {len(v) for v in data.values()}
        if len(lengths) != 1:
            raise ValueError(f"table '{title}': each column needs the same length.")

        def cell(x):
            if isinstance(x, str):
                return x
            n = _number(x)
            return "" if n is None else n

        keep = _keep(lengths.pop())
        marks = {"from_csv": True} if getattr(self, "csv", None) is not None and taken else {}
        self._add("table", title, note, line, traced=traced, columns=list(data), **marks,
                  rows=[[cell(data[name][i]) for name in data] for i in keep])


# ---------------------------------------------------------------- matplotlib

def open_figures():
    """The matplotlib figures that exist now."""
    pyplot = sys.modules.get("matplotlib.pyplot")
    return set(pyplot.get_fignums()) if pyplot else set()


def take_figures(before):
    """Each new matplotlib figure, as a picture and the numbers of its lines."""
    pyplot = sys.modules.get("matplotlib.pyplot")
    if not pyplot:
        return []
    found = []
    for number in pyplot.get_fignums():
        if number in before:
            continue
        figure = pyplot.figure(number)
        axes = figure.get_axes()
        top = getattr(figure, "_suptitle", None)
        title = ((top.get_text() if top else "")
                 or next((a.get_title() for a in axes if a.get_title()), "")
                 or f"Figure {len(found) + 1}")
        picture, kind = io.BytesIO(), "svg+xml"
        figure.savefig(picture, format="svg", bbox_inches="tight")
        if picture.tell() > 400_000:  # a dense plot is smaller as pixels
            picture, kind = io.BytesIO(), "png"
            figure.savefig(picture, format="png", dpi=140, bbox_inches="tight")
        lines = []
        for ax in axes:
            for line in ax.get_lines():
                # A reference line across the chart is not data.
                if not line.get_transform().contains_branch(ax.transData):
                    continue
                x = [_number(v) for v in line.get_xdata()]
                y = [_number(v) for v in line.get_ydata()]
                if len(x) < 2 or all(v is None for v in x):
                    continue
                name = str(line.get_label())
                keep = _keep(len(x))
                lines.append({
                    "name": f"line {len(lines) + 1}" if name.startswith("_") else name,
                    "x_label": ax.get_xlabel() or "x",
                    "y_label": ax.get_ylabel() or "y",
                    "x": [x[i] for i in keep], "y": [y[i] for i in keep]})
        found.append({
            "kind": "image", "title": title, "note": "", "line": 0,
            "traced": False, "lines": lines,
            "source": f"data:image/{kind};base64,"
                      + base64.b64encode(picture.getvalue()).decode()})
        pyplot.close(figure)
    return found
