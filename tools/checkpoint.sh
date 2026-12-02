#!/bin/bash
# Checkpoints: named save points for ONE project folder that you can go back to.
# Kept with git inside the project folder, only on this laptop. Never add a remote. Nothing is uploaded.
#
#   tools/checkpoint.sh PROJECT list              show all checkpoints
#   tools/checkpoint.sh PROJECT save "name"       save the project as the next checkpoint
#   tools/checkpoint.sh PROJECT restore N         go back to checkpoint N (the current state is saved first)
#
# PROJECT is a folder path or a name in projects/. A checkpoint holds data.json, photos, inbox, notes and
# chapter lists. It does not hold build/ (working files), backups/ or finished videos; those stay on disk.

set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
P="${1:?Use: tools/checkpoint.sh PROJECT list | save \"name\" | restore N}"
[ -f "$P/project.json" ] || P="$REPO/projects/$P"
[ -f "$P/project.json" ] || { echo "No project at $1"; exit 2; }
cd "$P"
cmd="${2:-list}"
G=(git -c user.name="${GIT_AUTHOR_NAME:-checkpoint}" -c user.email="${GIT_AUTHOR_EMAIL:-checkpoint@localhost}")

if [ ! -d .git ]; then
  git init -q
  printf 'build/\nbackups/\nout/*.mp4\n*.16k.wav\n.DS_Store\n' > .gitignore
fi
if [ -n "$(git remote)" ]; then
  echo "STOP: this project has a git remote. Project folders must stay on this laptop. Remove the remote first."
  exit 3
fi

case "$cmd" in
  list)
    git tag -l 'checkpoint-*' --sort=version:refname \
      --format='%(refname:short)   %(creatordate:format:%Y-%m-%d %H:%M)   %(contents:subject)'
    ;;
  save)
    name="${3:?Give the checkpoint a short name in quotes}"
    last=$(git tag -l 'checkpoint-*' | sed 's/checkpoint-//' | sort -n | tail -1)
    n=$(( ${last:-0} + 1 ))
    python3 "$REPO/tools/build_map.py" "$P" >/dev/null
    printf -- '- **Checkpoint %s** (%s): %s\n' "$n" "$(date '+%Y-%m-%d %H:%M')" "$name" >> CHECKPOINTS.md
    git add -A
    "${G[@]}" commit -q -m "Checkpoint $n: $name" --allow-empty
    "${G[@]}" tag -a "checkpoint-$n" -m "Checkpoint $n: $name"
    echo "Saved checkpoint $n: $name"
    ;;
  restore)
    n="${3:?Give the checkpoint number}"
    git rev-parse -q --verify "refs/tags/checkpoint-$n" >/dev/null || { echo "There is no checkpoint $n"; exit 1; }
    if [ -n "$(git status --porcelain)" ]; then
      git add -A
      "${G[@]}" commit -q -m "Auto-save before going back to checkpoint $n"
    fi
    safety="before-restore-$(date '+%Y%m%d-%H%M%S')"
    git tag "$safety"
    git reset -q --hard "checkpoint-$n"
    python3 "$REPO/tools/build_map.py" "$P" --note "Went back to checkpoint $n."
    echo "Now at checkpoint $n. The state from just before is kept under the name '$safety'."
    ;;
  *)
    echo "Use: tools/checkpoint.sh PROJECT list | save \"name\" | restore N"
    exit 2
    ;;
esac
