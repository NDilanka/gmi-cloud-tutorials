# Docs link doctor: repair broken links in a docs folder

Sponsored by GMI Cloud.

This tutorial finds broken Markdown links in a small docs folder. For each broken link, it lists the files in the same folder that the link could mean. A text model picks one of them, or answers "none". Each pick is checked, turned into a diff, applied to a disposable copy, rescanned, and scored against an answer key.

This public copy runs offline. It replays saved replies, so every step can be read and run without a model call.

## What is real and what is not

- The series asked a GMI Cloud text model once for each broken link. That live step is not in this copy.
- The replies in `fixtures/replies/` are synthetic. They were written by hand from the answer key to show the reply format. They are not model output.
- The series' live runs are not reproduced here. No model replies, diffs or scores from those runs appear in this copy.
- The score checks the code: the reply check, the diff, the disposable apply and the rescan. It does not measure how accurate any model is.
- The fixture pages describe an invented product called Lantern. Its links and pages are made up for the test.

## The fixture folder

`fixtures/docs/` holds eight pages. Six links point to files that are not there:

| Page | Link as written | Answer key |
| --- | --- | --- |
| `api/reference.md` | `auth.md` | `api/authentication.md` |
| `api/reference.md` | `rate-limts.md` | `api/rate-limits.md` |
| `config.md` | `api/webhooks.md` | `none` |
| `guides/quickstart.md` | `../confg.md` | `config.md` |
| `guides/quickstart.md` | `../api/keys.md` | `api/api-keys.md` |
| `guides/quickstart.md` | `install-linux.md` | `guides/installing-linux.md` |

The `config.md` link is the trap. A similar page exists, but it covers a different topic, so the right answer is no fix.

## The prompt

The model gets this system prompt:

```text
You repair broken links in a documentation folder. Reply with one JSON object and nothing else.
```

The user prompt is the instructions below, followed by the details of one link and its candidates. The wording is the same the series sent. This copy does not send it anywhere.

```text
A Markdown link in a docs folder points to a file that is not there. Pick the file the link was meant to point to, from the candidate list only. If no candidate clearly fits what the link is for, answer "none". Do not guess, and do not name a file that is not in the list.
Reply with one JSON object with exactly two keys, "pick" and "reason". "pick" is one candidate path exactly as written, or "none". "reason" is one short sentence. No code fence, no other text.

File: guides/quickstart.md
Link text: configuration guide
Link target as written: ../confg.md
Line: 1. Read the [configuration guide](../confg.md) and set your project name.

Candidates:
- config.md: Configuration
```

## Reply check

A reply passes only if:

- It is one JSON object with exactly the keys `pick` and `reason`, with no code fence and no other text.
- `pick` is one of the candidate paths, written exactly as listed, or `none`.
- `reason` is not empty and is at most 200 characters.

A refused reply stops the run. The text is still saved to `out/replies/` so you can read what went wrong.

## Diff and disposable copy

Accepted picks other than `none` become a unified diff. `replay` writes the diff to `out/proposed.patch` and changes nothing else. `fix --apply` copies the fixture folder to `out/disposable/docs`, rewrites the links there, and rescans the copy. It refuses any target outside `out/disposable`. The fixture folder is never written.

## Data flow

1. `checker.py` finds broken Markdown links. It skips web addresses and in-page anchors. It lists candidates from the folder's own pages with similar file names.
2. `repair.py` builds the prompt for each link and checks the reply.
3. `pipeline.py` runs one link at a time. It stops at the first error or refused reply.
4. `backend.py` in this copy reads `fixtures/replies/link01.txt` to `link06.txt`, in the order the links are checked.
5. `fixer.py` builds the diff and applies it to the disposable copy.
6. `score.py` compares each pick with the answer key, and counts broken links before and after the rescan.

## Run it

Needs Python 3 and nothing else. From the folder:

```powershell
.\demo.ps1
```

Or step by step:

```powershell
py -3 -m unittest discover -s tests -t . -v
py -3 -m docs_doctor check --docs fixtures\docs --out out\check.json
py -3 -m docs_doctor replay --docs fixtures\docs --out out
py -3 -m docs_doctor fix --picks out\picks.json --docs fixtures\docs --out out
py -3 -m docs_doctor fix --picks out\picks.json --docs fixtures\docs --out out --apply --target out\disposable\docs
py -3 -m docs_doctor score --picks out\picks.json --docs fixtures\docs --target out\disposable\docs --out-json out\score.json
```

## Clean run

From a fresh copy of this folder, `demo.ps1` gave:

- Tests: 26 run, OK
- Check: 6 broken links
- Replay: 6 accepted, 0 rejected, 0 error
- Apply: 2 pages changed in the disposable copy; 1 broken link left after the rescan
- Score: 5 of 5 fixes correct, 1 abstention correct, 0 wrong picks; broken links 6 before and 1 after

The matches show that the code's comparison works on these fixtures. They are not a model result.

## Tests

- Checker (4): the six broken links match the key, the trap page is a candidate, candidates come from the folder and never include the source page, and web links and anchors are skipped
- Repair (7): the reply check (accepts a candidate or `none`, refuses a pick outside the list, extra keys, code fences, empty or long reasons), relative rewrites, fragments kept, abstentions change nothing, and the prompt lists candidates without naming the answer key
- Fixer (3): the disposable copy only, refusal of targets outside it, and the rescan
- Pipeline (3): accepted picks and abstentions both run, and a refused pick or a backend error stops the run with no retry
- Score (3): counts of fixes, wrong picks and abstentions, a missing key entry is an error, and a refused outcome is not scored
- Command line (6): check, replay, a missing reply, the dry run, refusal of targets outside the disposable area, and score without a copy

## Limits

- Six broken links in one small invented folder. This is a small sample.
- The replies and the answer key are written by hand. The score checks the code, not a model.
- Picks come only from the folder's own pages. The code cannot judge meaning. The reason sentence is shown for review and is not checked for truth.
- Only the disposable copy is changed. Nothing is pushed or sent.

## Folder layout

```text
docs_doctor/   link checker, repair prompt and reply check, pipeline, fixer, scorer, offline backend, command line
fixtures/      docs/ (eight invented pages), answer_key.json, replies/ (synthetic)
tests/         offline unit tests and a command line test
demo.ps1       tests, check, replay, diff, disposable apply and score in one run
```

## Not included

The live client, the run records and saved outputs from the series' live runs, the clip tool, and notes kept outside this repo are not in this copy.

Licensed under the MIT License. See the root `LICENSE`.
