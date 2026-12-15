"""Run showwork on your own computer.

  python3 run.py                    open the website
  python3 run.py rde/rde_chamber    print the answers and open one page
  python3 run.py --csv FILE         run a script here and write FILE's .csv, for a
                                    module that the browser cannot run

Add --no-open to not open a browser. Press Ctrl+C to stop the website.
"""
import functools
import http.server
import json
import sys
import webbrowser
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import showwork  # noqa: E402
import showwork_page  # noqa: E402


def file_list():
    """The same list that GitHub makes from files.json."""
    return ["/" + p.relative_to(ROOT).as_posix()
            for folder in ("scripts", "records")
            for p in sorted((ROOT / folder).rglob("*"))
            if p.is_file() and not p.name.startswith((".", "_"))
            and "__pycache__" not in p.parts]


def newest_change():
    """The time of the last change to a file that the website uses."""
    files = [ROOT / "index.html", *ROOT.glob("showwork*.py")]
    for folder in ("site", "scripts", "records"):
        files += (ROOT / folder).rglob("*")
    return max(p.stat().st_mtime for p in files
               if p.is_file() and "__pycache__" not in p.parts)


class Handler(http.server.SimpleHTTPRequestHandler):
    def is_page(self):
        return self.path.split("?")[0] in ("/", "/index.html")

    def send_head(self):
        if self.is_page():  # never "not changed": another file can be newer
            del self.headers["If-Modified-Since"]
        return super().send_head()

    def send_header(self, name, value):
        # The page shows this time as "Updated". GitHub sends the publish time.
        if name == "Last-Modified" and self.is_page():
            value = self.date_time_string(newest_change())
        super().send_header(name, value)

    def do_GET(self):
        if self.path.split("?")[0] != "/files.json":
            return super().do_GET()
        data = json.dumps(file_list()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def website(open_browser):
    handler = functools.partial(Handler, directory=str(ROOT))
    for port in range(8000, 8020):
        try:
            # 127.0.0.1: only this computer can open it.
            server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
            break
        except OSError:
            continue
    else:
        sys.exit("Ports 8000 to 8019 are all busy.")
    address = f"http://127.0.0.1:{port}/"
    print(f"Website: {address}\nPress Ctrl+C to stop.", flush=True)
    if open_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def one_script(name, open_browser):
    script_id = name[:-3] if name.endswith(".py") else name
    if script_id.startswith("scripts/"):
        script_id = script_id[len("scripts/"):]
    try:
        sheet = showwork.Run(ROOT).load(script_id)
    except ValueError as error:
        have = "\n  ".join(showwork.Run(ROOT).scripts())
        sys.exit(f"{error}\n\nScripts:\n  {have}")
    page = ROOT / "out" / (script_id.replace("/", "-") + ".html")
    page.parent.mkdir(exist_ok=True)
    page.write_text(showwork_page.render(sheet, f"scripts/{script_id}.py"),
                    encoding="utf-8")
    print(sheet.summary())
    print(f"\nPage: {page}")
    if open_browser:
        webbrowser.open(page.as_uri())


def write_csv(name):
    """Run a script here, and write the CSV file that the website can read."""
    path = Path(name).expanduser().resolve()
    if not path.is_file():
        sys.exit(f"There is no file {name}")
    import showwork_values
    showwork._loading = [showwork.Run(ROOT), f"mine/{path.stem}", None]
    showwork.run_file(path)
    sheet = showwork._loading[2]
    if sheet is None:
        sys.exit(f"{path.name} makes no Sheet")
    out = path.with_suffix(".csv")
    out.write_text(showwork_values.write(sheet, f"{path.name} run on {date.today()}"),
                   encoding="utf-8")
    print(f"Saved: {out}\nImport {path.name} and {out.name} together on the website.")


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    show = "--no-open" not in sys.argv
    if "--csv" in sys.argv:
        if not names:
            sys.exit("Say which file: python3 run.py --csv path/to/script.py")
        write_csv(names[0])
    elif names:
        one_script(names[0], show)
    else:
        website(show)
