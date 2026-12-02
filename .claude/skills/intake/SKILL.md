---
name: intake
description: Read everything in a project's inbox (photos, videos, voice notes, documents) and turn it into draft pins and lists. Use for "intake", "read the new files", "I added photos", or after files land in inbox/.
---

# Intake

1. Check the inbox has files: `ls projects/NAME/inbox`.
2. Run `python3 tools/intake.py NAME`.
   - Speech to text is slow and uses the GPU. If another big job is running, or the user is in a
     hurry, add `--no-transcribe` and run it later.
3. Tell the user, in short:
   - how many draft pins were made (photos within 10 m of each other join one pin),
   - which files **need a place** (no location inside: often WhatsApp copies),
   - which documents are on the **read first** list.
4. **Documents first.** Read every file on the "to read first" list before any research. Put the
   facts you find in `data.json` `facts`, each with `source` and `how_sure`. Mark the document
   `"read": true`.
5. **Files that need a place.** Ask the team to send them again as a WhatsApp "document", or find
   the place by hand with the owner. Then:
   `python3 tools/intake.py NAME --place FILE=LAT,LNG` (or `FILE=DIGIPIN`).
   Placed by hand = `how_sure: "not sure"` until checked.
6. Read the transcripts in `transcripts/` for places and facts. They may be in another language:
   give the meaning in English next to the words.
7. Build the map (`python3 tools/build_map.py NAME --note "Intake: N new drafts"`). All new pins
   sit in the Drafts folder until checked.
8. Checkpoint: `tools/checkpoint.sh NAME save "Intake"`.

Every pin starts with `"draft": true`, a `how_sure`, and `sources` (file, time, phone).
