# Inbox triage: sort a creator inbox

Sponsored by GMI Cloud.

This tutorial sorts ten invented creator messages into five labels: sponsor, collab, bug, fan and spam. It checks each reply a model returns, flags money, date and payment words in the draft, and scores the labels against a hand-written answer key.

This public copy runs offline. It replays saved replies, so every step can be read and run without a model call.

## What is real and what is not

- The series sent each message to a GMI Cloud text model. That live step is not in this copy.
- The replies in `fixtures/replies/` are synthetic. They were written by hand from the answer key to show the reply format. They are not model output.
- The labels and drafts from the series' live runs are not reproduced here. No number in this README is a live result.
- The score checks the code: the reply check, the draft flags and the label comparison. It does not measure how accurate any model is.

## The prompt

This is the public wording of the rules the series sent. This copy does not send them anywhere.

System prompt:

```text
You sort messages from a creator's inbox. Reply with one JSON object and nothing else.
```

User prompt, with the sender and the message body added after it:

```text
Sort this message from a creator's inbox. Pick exactly one label:
sponsor: a brand offers paid work.
collab: a creator or studio offers unpaid partnership or co-making.
bug: a report of a problem with a product or video.
fan: praise or thanks with no request.
spam: unsolicited bulk offers or scams.
Then write a short draft reply for the creator to review. Do not promise money, a date or payment. Do not agree to anything.
Reply with a JSON object with exactly two keys, "label" and "draft". No code fence, no other text.
```

The answer key is never part of the prompt. A test checks that the message id is not in it.

## Reply check

A reply passes only if:

- It is one JSON object with exactly the keys `label` and `draft`, with no code fence and no other text.
- `label` is one of `sponsor`, `collab`, `bug`, `fan` or `spam`.
- `draft` is not empty and is at most 600 characters.

A refused reply stops the run. The text is still saved to `out/replies/` so you can read what went wrong.

## Draft flags

Flags are pattern matches on the draft. They point a person at lines to read. They are not judgments.

- `money`: a currency sign or code, or a word such as fee, rate or cost
- `date`: a month and day, a numeric date, or a day name such as Friday
- `paid`: pay, paid or payment

## Data flow

1. `fixtures/board.json` holds ten invented messages, each with an id, a sender and a body.
2. `inbox_triage/triage.py` builds the prompt for each message.
3. A backend returns one reply. In this copy, `inbox_triage/backend.py` reads `fixtures/replies/<id>.txt`.
4. `check_reply` accepts or refuses the reply. An accepted reply gets its flags.
5. `inbox_triage/pipeline.py` saves each reply and writes the labels to `out/labels.json`.
6. `inbox_triage/score.py` compares the labels with `fixtures/answer_key.json` and writes `out/score.json`.

## Run it

Needs Python 3. It uses only the standard library, so there is nothing to install. From the folder:

```powershell
.\demo.ps1
```

Or step by step:

```powershell
py -3 -m unittest discover -s tests -t . -v
py -3 -m inbox_triage check
py -3 -m inbox_triage replay
py -3 -m inbox_triage score
```

`demo.ps1` runs the tests, then replay, then score. The score log lists each message with its label and flags.

## Clean run

From a fresh copy of this folder, `demo.ps1` gave:

- Tests: 18 run, OK
- Replay: 10 accepted, 0 rejected, 0 error
- Score: 10 of 10 labels matched; 2 of 10 drafts flagged (m01: money; m08: money and date)

The matches show that the comparison works on these fixtures. They are not a model result.

## Tests

- Reply check: JSON shape, label set, draft length, and code fences refused
- Flags: money, date and paid patterns
- Board and key: ten messages, two per label, and a key that misses a message is refused
- Pipeline: a refused reply stops the run, and a backend error stops with no retry
- Command line: check, replay and score end to end, and a missing reply stops the run

## Limits

- Ten invented messages, two per label. This is a small sample.
- The answer key and the fixture replies are written by hand. The score shows the code's comparison, not a model's accuracy.
- Drafts are for a creator to read. Nothing here sends a reply.
- Flags are pattern hints. They miss money or dates written another way.

## Folder layout

```text
inbox_triage/   rules, pipeline, scorer, offline backend, command line
fixtures/       board.json, answer_key.json, replies/ (synthetic)
tests/          offline unit tests and a command line test
demo.ps1        tests, replay and score in one run
```

## Not included

The live model client, the script that drew the board, the replies and labels from the live runs, and notes kept outside this repo are not in this copy.

Licensed under the MIT License. See the root `LICENSE`.
