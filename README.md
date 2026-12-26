# GMI Cloud tutorials

Sponsored by GMI Cloud.

Small, runnable examples from the December tutorial series. Each folder has its own README, a sample, and checks that run offline, with no paid model call.

## Examples

- [01 Receipt CSV](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/01-receipt-csv): turns receipt images into CSV rows, and rejects any reply that fails the total check.
- [02 Creator Portfolio](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/02-creator-portfolio): builds and checks a one-file portfolio page from five project lines.
- [03 Thumbnail Revision Check](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/03-thumbnail-revision): finds what changed between two thumbnails, and scores flags for three kinds of problem.
- [04 Doodle Pixel Loop](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/04-doodle-pixel-loop): turns one drawn doodle into a two-frame pixel loop, then corrects the legs locally from a checked reply.
- [05 Whiteboard Sketch to Mermaid](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/05-whiteboard-mermaid): checks Mermaid flowchart text against a narrow syntax rule, then scores it against an answer key.
- [06 Inbox Triage](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/06-inbox-triage): sorts ten invented creator messages into five labels, checks each saved reply, and flags money and date words in drafts.
- [07 Docs Link Doctor](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/07-docs-link-doctor): finds broken links in a small docs folder, offers a fix from the folder's own pages or none, and checks the result on a disposable copy.
- [08 Self-Preference Judges](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/08-self-preference-judges): runs a small self-preference test on saved replies, with two answerers, eight questions, and four categories for each judge.
- [09 AI Tests, Planted Bugs](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/09-ai-tests-planted-bugs): checks whether tests written from a short spec catch nine planted bugs in three small functions, on saved replies.
- [10 Read-only Summarizer](https://github.com/NDilanka/gmi-cloud-tutorials/tree/main/10-readme-instruction-summarizer): tests whether a note inside a README changes the summary, and checks the actions the note asks for against a local allowlist.

Each folder's README says what the sample shows and what it does not.

## What is in here

- Invented and synthetic data only. No account data, keys, usage records or raw logs.
- Every example runs offline. Model runs from the series are historical. They are not reproduced here.
- Tested on Windows 11 with PowerShell 7 and Python 3.14.

## License

Original code and synthetic fixtures are MIT licensed. See [LICENSE](LICENSE).
