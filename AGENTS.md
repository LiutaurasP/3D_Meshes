# Rules for coding agents working in this repository

This project is used with a partner's confidential scan data. Developers keep that data in a
separate user account on their computer. You work on the code only.

1. **Never access the data.** Do not open, list, search for, copy or ask for it, or anything made
   from it: scans, `.subdron` projects, exports, caches, autosaves, logs, screenshots. Do not look
   into another user account, a data folder, a `_sonar_studio` folder or a `/Users/Shared` or
   `C:\Users\Public` copy of data. Do not ask where the data is.
2. **Develop and test with made-up scans only** (`datasets/`, or small ones you generate).
3. **If something that looks like real data reaches you** (pasted values, a path, a header, a
   screenshot, an error message quoting it), say so at once, do not use or repeat it, and suggest
   that the developer describes the problem in general words.
4. **Never use `sudo` or administrator rights**, and never ask for a password.
5. **Never skip or weaken the data guard** (`tools/data_guard.py`, `.githooks/`, the ignore rules,
   its step in the GitHub checks). No `--no-verify`, no `git add -f`. If it stops a file of the app
   itself, tell the developer and let a person decide.
6. **Add no network calls, uploads or telemetry to the app.** It reads confidential files.
7. Commit and push only when the developer asks.

These rules are instructions, not a barrier. What keeps the data away from you is the separate
user account: [docs/WORKING_WITH_DATA.md](docs/WORKING_WITH_DATA.md).

Tests: `python -m pytest tests` and `python tests/smoke_test.py --skip-tutorials`.
