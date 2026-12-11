"""Archived: the parts of showwork_site.py that served the face maker."""

# ---------------------------------------------------------------- sign in

def set_me(profile):
    """profile: JSON {"name": ..., "face": ...}, or {} to sign out."""
    ME.clear()
    ME.update(json.loads(profile))


def face_of(name):
    """The small picture of one person."""
    new_run()
    return avatar.face(name)


def face_data(name):
    """JSON: the parts of a saved face."""
    new_run()
    known = avatar.find(name)
    return json.dumps(known["face"] if known else avatar.random_face())


def random_face():
    return json.dumps(avatar.random_face())


def builder(face):
    return avatar.builder(json.loads(face))


def me_page():
    """Sign in, and build your avatar."""
    esc = page.esc
    new_run()
    name = ME.get("name", "")
    if name:
        top = (f'<div class="signed-in">{avatar.face(name)}<span>You are signed '
               f"in as <b>{esc(name)}</b>.</span>"
               "<button data-signout>Sign out</button></div>")
    else:
        buttons = "".join(
            f'<button data-signin="{esc(p["name"])}">{avatar.draw(p["face"])}'
            f'<span>{esc(p["name"])}</span></button>' for p in avatar.people())
        top = (f'<h2>Been here before? <span>click your face</span></h2>'
               f'<div class="people">{buttons}</div>' if buttons else "")
    return (
        f"<header><h1>{'Your avatar' if name else 'Sign in'}</h1>"
        '<p class="sub">Make a face and type your name. They show next to '
        "everything that you save.</p>"
        '<p class="cite">There is no password. This only picks your name on '
        "this computer. GitHub records which account saves each file.</p></header>"
        f"{top}<h2>{'Change your face' if name else 'Make your face'}</h2>"
        '<div class="builder"></div>'
        '<label class="name-line">Your name '
        f'<input class="field" id="myname" value="{esc(name)}" autocomplete="off"></label>'
        '<div class="acts"><button class="primary" data-save-me>Save</button>'
        "<button data-share-me>Save and show my team…</button>"
        '<button data-random>Surprise me</button></div>'
        '<p class="err" id="me-err"></p>')
