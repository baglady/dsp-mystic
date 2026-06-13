---
name: git-sync-embedded-device
description: Use this skill when a user needs to repeatedly transfer or update code/config files on an embedded Linux device they access over SSH (norns, Raspberry Pi, similar) and other transfer methods are proving unreliable. Especially relevant after SMB/Samba drag-and-drop silently fails to overwrite, FileZilla/SFTP is fiddly, or pasting large files into nano/heredocs truncates or mangles (em-dashes, long lines, mobile SSH paste limits). Establishes a git-based workflow so updates become a single `git pull` on the device. Also the right skill when setting up version control for an ongoing project that will be iterated on across many sessions.
---

# Git Sync to Embedded Devices

## Why reach for this

In practice, the common file-transfer methods to embedded devices each have
failure modes that waste enormous time:
- **SMB/Samba drag-and-drop**: can report success (timestamps update) while
  the file content does NOT actually change on disk. Maddening and silent.
- **Pasting into nano / `cat <<EOF`**: large files truncate; mobile SSH
  clients have paste-buffer limits; non-ASCII chars (em-dashes, smart
  quotes) get mangled; heredocs break on special characters.
- **base64 paste**: works but unwieldy for multi-KB files; one dropped
  character corrupts the whole decode.

Git sidesteps all of it. Embedded Linux devices like norns ship with `git`,
and `git clone`/`git pull` is the community-standard install method anyway.

## Setup (one-time)

1. Put the project in a GitHub repo, push from the dev machine:
   ```
   git init && git add . && git commit -m "init"
   git branch -M main
   git remote add origin https://github.com/<user>/<repo>.git
   git push -u origin main
   ```
2. Clone onto the device over SSH:
   ```
   cd ~/dust/code   # norns scripts dir; adjust per device
   git clone https://github.com/<user>/<repo>.git
   ```
3. If the device expects a file at a fixed path, symlink into the clone so
   pulls update it in place:
   ```
   ln -sf ~/dust/code/<repo>/path/to/file.lua ~/dust/code/expected/file.lua
   ```

## Everyday loop

- Dev machine: `git add . && git commit -m "..." && git push`
- Device: `cd ~/dust/code/<repo> && git pull`
- Reload the app as appropriate (re-select script / restart server).

Quick text edits can be made in GitHub's web UI (even from a phone), then
just `git pull` on the device -- no dev machine needed in the loop.

## Auth

- Public repo: `git pull` needs no credentials. Simplest for non-sensitive
  project files; prefer this for live-show prep.
- Private repo over https: GitHub rejects passwords -- need a Personal
  Access Token or an SSH deploy key on the device. Only bother if the repo
  genuinely must be private.

## .gitignore essentials

Exclude large/ephemeral/generated content so pulls stay fast and clean:
```
uploads/          # user-contributed media, large
__pycache__/      # python bytecode
*.pyc
.DS_Store
```

## Verification habit

After the first `git pull`, confirm content actually landed (the SMB
failure mode taught this): check a distinctive string and the byte size,
e.g. `grep SENTINEL file && wc -c file`, comparing against the known-good
size from the dev machine. Don't trust timestamps alone.
