---
name: setup
description: Check this Mac has every tool the kit needs and install what is missing, asking before each install. Use for "set up", "install", "what is missing", or when the session start says something is missing.
---

# Set up the Mac

Mac only for now. Everything is free.

1. Run `python3 tools/doctor.py`. It lists each tool as ok or MISSING, with the command to get it.
2. Tell the user, in a short list, what is missing and what each one is for.
3. Ask before installing anything. On "go", run `python3 tools/doctor.py --install`. It asks
   again (y/N) before each install. The user types the answers, not you.
4. If an install asks for a password (Homebrew, casks), stop and let the user type it. Never
   type a password and never approve a permission prompt for them.
5. Run `python3 tools/doctor.py` again and report what is left.

Notes:
- `whisper-cli` and its model (about 550 MB) are optional: they turn speech into text.
- The video renderer needs Google Chrome and `npm install --prefix tools/render`.
- 3D tools are experimental: `python3 tools/doctor.py --3d`. See the `make-3d` skill.
- Google Earth Pro: start it with `tools/earth/earth_start.sh PROJECT`, never by opening a file
  first (a hidden question box can make it look frozen).
