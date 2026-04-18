# Push to github.com/14ops/marihacks-monika

Sandbox has no SSH key on GitHub so you push from your machine.

## Option A, fastest, use the SSH tarball

Remote is already set to `git@github.com:14ops/marihacks-monika.git`.

```bash
mkdir ~/marihacks-monika && cd ~/marihacks-monika
tar xzf /path/to/marihacks-monika-ssh.tar.gz
git push -u origin main
```

One command to ship. Make sure your SSH key is loaded (`ssh -T git@github.com` should print a hello).

## Option B, fresh init from the folder

```bash
cd /path/to/marihacks-monika-repo
git init -b main
git add .
git commit -m "MariHacks 2026 initial submission"
git remote add origin https://github.com/14ops/marihacks-monika.git
git push -u origin main
```

## What is in the bundle

46 files, 492K source, 576K tarball.

- marihacks/ FastAPI bridge, WebSocket, Obsidian plugin, constellation.html, demo vault, captured events, static preview png
- monika/ agent swarm, memory store, core runtime
- pyproject.toml, README.md, .gitignore

Excluded: hardware/, firmware/, docs/, archive_docs/, drc files, ROADMAP/TASKS/JOURNAL/PROJECT_STATUS, config/, logs/, tests/, scripts/, tools/, __pycache__, voice/

## If push fails on auth

Use a personal access token:

```bash
git push -u origin main
# Username: 14ops
# Password: ghp_xxx_your_token
```

Or switch to SSH:

```bash
git remote set-url origin git@github.com:14ops/marihacks-monika.git
git push -u origin main
```
