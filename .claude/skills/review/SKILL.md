---
name: review
description: A fresh-eyes review at the end of a big piece of work, written for the owner. Use for "review", "check everything", "what is weak", or at the end of the start flow.
---

# Review

1. Look at the work as a newcomer: the map, the videos, `data.json`, STATUS.
   If possible, use one side agent (cheaper model) that has NOT seen the work, and give it the
   files, not your conclusions.
2. Check:
   - every pin, line, area and fact has `how_sure` and `sources`
   - no `sure` that rests on one side only
   - drafts still in the Drafts folder, and why
   - each fact in one video only (`python3 tools/check_repeats.py NAME`)
   - every place named in a video has a picture
   - nothing left the laptop that should not have
   - steps that were slow, and why
3. Write it for the owner, in simple English, under these headings:
   **What is good**, **What is weak**, **What I suggest** (numbered, smallest first),
   **Questions for you**.
4. **Make no changes yet.** Changes are made only after the owner approves each one.
   Speed fixes to tools (no change to content) may be made directly; say which.
5. Save the review as `projects/NAME/review_YYYY-MM-DD.md` and note it in STATUS.
