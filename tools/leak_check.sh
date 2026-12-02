#!/bin/bash
# Run before every commit. Fails if a file that git would commit holds a real project word,
# a personal path, or a real-looking position from an earlier project.
#   tools/leak_check.sh            (add your own words in tools/leak_words.txt, one per line; that file is not committed)
cd "$(dirname "$0")/.." || exit 2
# Only generic patterns live here. Your real place, people and company words go in tools/leak_words.txt
# (one per line, regex allowed). That file is never committed, so the list itself cannot leak.
WORDS='/Users/|/home/[a-z]'
EXTRA=""
[ -f tools/leak_words.txt ] && EXTRA="|$(grep -v '^\s*$' tools/leak_words.txt | paste -sd'|' -)"
[ -f tools/leak_words.txt ] || echo "note: tools/leak_words.txt is missing, so only generic checks run. Add your project's real words there."
FILES=$(git ls-files --cached --others --exclude-standard | grep -v '^tools/leak_words.txt$')
HITS=$(echo "$FILES" | grep -v '^tools/leak_check.sh$' | tr '\n' '\0' | xargs -0 grep -niIE "$WORDS$EXTRA" 2>/dev/null)
if [ -n "$HITS" ]; then
  echo "LEAK CHECK FAILED:"
  echo "$HITS"
  exit 1
fi
# binary files: look inside JPEG/PNG metadata for a GPS position or a name
for f in $(echo "$FILES" | grep -iE '\.(jpe?g|png|heic)$'); do
  if exiftool -q -GPSLatitude -Artist -OwnerName "$f" | grep -q .; then echo "LEAK CHECK FAILED: metadata in $f"; exit 1; fi
done
echo "leak check: clean ($(echo "$FILES" | wc -l | tr -d ' ') files)"
