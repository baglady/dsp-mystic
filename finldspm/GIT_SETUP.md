# Git setup — sync this project with norns

This replaces the SMB / FileZilla / copy-paste file-transfer pain. Once set
up, updating norns is one command: `git pull`.

## The idea

Keep this whole project in a Git repo (on GitHub). Your norns has a *clone*
of it. When we change a file together, you push from your computer (or I
hand you updated files you commit), then on norns you `git pull` and the new
versions land instantly — no drag-and-drop, no truncated pastes.

norns runs full Linux with `git` already installed, and `git clone` is the
*recommended* way to install scripts, so this is well-trodden ground.

## One-time setup

### 1. Make the GitHub repo
On your computer (or github.com web UI): create a new repo, e.g.
`dsp-mystic`. Public is simplest; private works too but norns will prompt
for credentials on pull.

### 2. Push this project into it
From the project folder on your computer:
```
cd norns_project
git init
git add .
git commit -m "initial: barcode + web control + touchosc + skills"
git branch -M main
git remote add origin https://github.com/<youruser>/dsp-mystic.git
git push -u origin main
```

### 3. Clone it onto norns
SSH in, then:
```
cd ~/dust/code
git clone https://github.com/<youruser>/dsp-mystic.git
```
Now the script lives at `~/dust/code/dsp-mystic/barcode_lua/barcode.lua`
and the web bridge at `~/dust/code/dsp-mystic/barcode_web/`.

Two ways to make norns actually *use* the barcode script from here:
- **Symlink** it to where norns expects it:
  ```
  ln -sf ~/dust/code/dsp-mystic/barcode_lua/barcode.lua ~/dust/code/barcode/barcode.lua
  ```
  (so `git pull` updates the file barcode already loads), OR
- just run barcode from `dsp-mystic/barcode_lua/` directly if you re-point
  your SELECT entry there.

The web bridge you run straight from the clone:
```
cd ~/dust/code/dsp-mystic/barcode_web
python3 server.py
```

## The everyday loop

When we change something:

1. On your computer, get the updated files into the repo folder, then:
   ```
   git add .
   git commit -m "what changed"
   git push
   ```
2. On norns (SSH):
   ```
   cd ~/dust/code/dsp-mystic
   git pull
   ```
3. Reload: for `barcode.lua`, re-select the script on norns (or in Maiden).
   For the web bridge, Ctrl+C and re-run `python3 server.py` (only needed if
   `server.py` itself changed — static files are picked up on browser
   reload with no restart).

That's it. No SMB, no FileZilla, no base64.

## If you don't want to use your computer as the middleman

You can edit directly in GitHub's web UI (pencil icon on any file, commit),
then just `git pull` on norns. Good for quick text tweaks to `config.js`
from your phone even.

## Auth notes

- **Public repo**: `git pull` just works, no login.
- **Private repo**: GitHub no longer accepts passwords over https; you'd
  need a Personal Access Token. Simplest path: keep the repo public (there's
  nothing sensitive here), or set up an SSH deploy key on norns. For a show,
  public is fine.

## Gotcha: uploads folder

The web bridge saves show media into `barcode_web/uploads/`. You do NOT want
those committed to git (they're large and ephemeral). A `.gitignore` in the
project root already excludes `uploads/` and Python `__pycache__/`.
