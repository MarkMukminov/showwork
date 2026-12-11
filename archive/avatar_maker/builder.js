// Archived: the parts of site/app.js that ran the face maker.

// ---------------------------------------------------------------- sign in

function storedProfile() {
  try { return JSON.parse(localStorage.getItem('showwork-me')); } catch { return null; }
}

// Sign in (a profile) or out (null).
function setProfile(profile) {
  me = profile?.name ? profile : null;
  try {
    if (me) {
      localStorage.setItem('showwork-me', JSON.stringify(me));
      remember(me.name);
    } else {
      localStorage.removeItem('showwork-me');
      localStorage.removeItem('showwork-name');
    }
  } catch { /* private window: it lasts until the reload */ }
  site.set_me(JSON.stringify(me || {}));
  const link = document.getElementById('me');
  link.innerHTML = me ? `${site.face_of(me.name)}<span>${esc(me.name)}</span>` : 'Sign in';
}

function showMe() {
  view.innerHTML = site.me_page();
  draft = draft || me?.face || JSON.parse(site.random_face());
  drawBuilder();
}

function drawBuilder() {
  view.querySelector('.builder').innerHTML = site.builder(JSON.stringify(draft));
}

function signIn(name) {
  draft = JSON.parse(site.face_data(name));
  setProfile({name, face: draft});
  showMe();
  tour.did('avatar');
}

function saveMe(share) {
  const name = document.getElementById('myname').value.trim();
  if (!name) {
    document.getElementById('me-err').textContent = 'Type your name.';
    return;
  }
  setProfile({name, face: draft});
  showMe();
  tour.did('avatar');
  const message = document.getElementById('me-err');
  message.textContent = 'Saved.';
  message.classList.add('saved');
  if (share) send(site.new_record('person', '', JSON.stringify(me)));
}

// In the click handler:
  else if (has('data-part')) {
    draft = {...draft, [button.dataset.part]: Number(button.dataset.option)};
    drawBuilder();
  } else if (has('data-random')) {
    draft = JSON.parse(site.random_face());
    drawBuilder();
  } else if (has('data-save-me')) saveMe(false);
  else if (has('data-share-me')) saveMe(true);
  else if (has('data-signin')) signIn(button.dataset.signin);
  else if (has('data-signout')) { setProfile(null); draft = null; showMe(); }
