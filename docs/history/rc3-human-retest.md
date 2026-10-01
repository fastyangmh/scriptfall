# Human clipboard re-test: passed

> Historical record: facts and results describe v0.1 release preparation, not the current development build. Generated acceptance outputs have been removed; reproduction tools and compliance evidence remain.

Reported by the human tester on 2026-09-28 in the actual packaged macOS application, before final RC3 versioning/rebuild.

- TextEdit → Scriptfall paste: passed.
- Second external editor → Scriptfall paste: passed (editor name not supplied).
- Multiline Python, indentation and punctuation: passed.
- Editing pasted code and Save / Run / Reload: passed.
- Scriptfall → external copy and cut: passed.
- Undo after cut/paste: passed.
- Unicode clipboard text: passed.

This records human evidence independently of the Cocoa/pbcopy automated harness.
Final RC3 artifact acceptance is recorded in the RC3 report retained in Git history.
