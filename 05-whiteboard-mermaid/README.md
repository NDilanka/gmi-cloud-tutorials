# 05 Whiteboard Sketch to Mermaid

Sponsored by GMI Cloud.

This example reads a hand-drawn flowchart and turns it into Mermaid code. The model step asks a vision model for the Mermaid text. The code keeps that text only if it passes a narrow Mermaid check, then scores it against an answer key. This public copy runs the check and the score offline, on replies written by hand.

This folder runs offline. It makes no model calls and needs no key.

## What is real and what is not

- The three sketches in `fixtures/sketches` are invented. `tools/make_sketches.py` draws them with the Windows handwriting font Ink Free. They are clean drawings, not photos of real whiteboards. The answer key is `fixtures/truth.json`: 18 boxes and 18 arrows, 8 of the arrows labelled.
- The replies in `fixtures/replies` were written by hand from the answer key. They are not model output. Sketch 03 has one arrow reversed on purpose, so the reversed-arrow path runs. Perfect scores on the first two sketches show that the check and the score work. They do not show how well a model reads sketches.
- The series ran one vision-model request per sketch. Those results are historical and are not reproduced here.

## The prompt

The series sent this system message and user text with each sketch. They are copied from `wb_mermaid/prompt.py`.

System:

```text
You convert whiteboard sketches to Mermaid flowchart code. Reply with the code only.
```

User:

```text
This picture is a whiteboard sketch of a flowchart. Write it as Mermaid flowchart code and follow these rules exactly.
The first line is: flowchart TD
Each box is one line: N1, N2, N3 and so on, in reading order, then the exact text inside the box in double quotes, for example N1["Drop-off"]
Each arrow is one line. Use N1 --> N2 when the arrow has no written label. Use N1 -- "text" --> N2 when it has a written label.
N1 is the box the arrow starts from, and N2 is the box it points to.
Copy box and arrow text exactly as written, including question marks. Do not add boxes or arrows that are not drawn.
Reply with the Mermaid code only: no code fence, no comments, no explanation.
```

## How the data flows

1. `replay` reads each sketch's saved reply from `fixtures/replies`. `sketch_01.png` pairs with `sketch_01.txt`. If a reply is missing, the run stops, and the sketches after it are not run.
2. Each reply is saved to `out/replies/` first. Then `mermaid.check` in `wb_mermaid/mermaid.py` applies the narrow check:
   - One code fence around the whole reply is removed. Nothing else is.
   - The first line must be `flowchart TD` or `flowchart LR`.
   - Every other line must be a box (`N1["Drop-off"]`), a plain arrow (`N1 --> N2`) or a labelled arrow (`N3 -- "yes" --> N4`).
   - Box text is 1 to 40 characters, and arrow text is 1 to 20. Allowed characters are letters, digits, space, and `. , ? ! ' & ( ) / + -`.
   - Limits: 80 lines, 25 boxes and 40 arrows. A box cannot be defined twice. An arrow cannot repeat, cannot point at a box that is not defined, and cannot point at its own box.
   - Comments, blank lines inside the code, clicks, styles, classes, links, subgraphs, directions, init blocks and accessibility fields are refused by name.
   - A reply that fails is rejected with a code, such as `bad_header`, `bad_syntax` or `forbidden_content`. No Mermaid file is written for it.
3. A reply that passes is saved as Mermaid in `out/mermaid/`, one line per box or arrow, in the order the reply gave them.
4. `score` compares the saved Mermaid with the answer key (`wb_mermaid/compare.py`):
   - A box matches when its text matches after ignoring case and punctuation. Box numbers do not matter.
   - An arrow matches when it runs from the right box to the right box. An arrow that points the wrong way is counted as reversed, not as both missing and extra.
   - Arrow text is checked only on arrows that match.
5. `score` writes `out/score.json` with precision and recall for boxes and for arrows.

## Results on the synthetic replies

| Sketch | Boxes matched | Arrows matched | Reversed | Arrow text right |
| --- | --- | --- | --- | --- |
| sketch_01 | 6 of 6 | 6 of 6 | 0 | 6 of 6 |
| sketch_02 | 6 of 6 | 6 of 6 | 0 | 6 of 6 |
| sketch_03 | 6 of 6 | 5 of 6 | 1 | 5 of 5 |
| Total | 18 of 18 | 17 of 18 | 1 | 17 of 17 |

"Arrow text right" counts only the arrows that matched. In sketch 03, the arrow from "Send code" to "Resend code" is reversed in the reply. The answer key has it the other way round, so its "try again" label is not checked.

## Run it offline

Use Windows PowerShell 7 and Python 3. The checks use only the Python standard library, so no packages are needed. The sketch generator is not part of the demo. It needs Pillow and the Ink Free font. This was tested with Python 3.14.3 on Windows 11. On other systems, use `python3` in place of `py -3`.

```powershell
.\demo.ps1
```

The demo runs the 28 unit tests, checks the three saved replies and scores them. Its output goes to `out/` and `logs/`, which are not part of the repository.

Or run the steps one at a time:

```powershell
py -3 -m unittest discover -s tests -t . -v
py -3 -m wb_mermaid replay
py -3 -m wb_mermaid score
```

## What a clean run showed

- Unit tests: 28 ran, all passed.
- Replay: 3 replies accepted, 0 rejected, and a Mermaid file saved for each.
- Score: 18 of 18 boxes matched, 17 of 18 arrows matched, and 1 arrow reversed.

## What the checks do not cover

- Whether a model reads real sketches well. The replies here are hand-written.
- Photos, messy drawings or other sketch styles.
- How the Mermaid text looks when drawn. This public copy does not render it, so it does not show that the diagrams look right.
- Valid Mermaid that uses styles, links, subgraphs or long text. The check refuses those on purpose.

## Folder layout

- `wb_mermaid/`: the Mermaid check, the scoring, the replay pipeline, the replay reader, the prompt text and the command line.
- `tools/make_sketches.py`: draws the sketches and writes the answer key. It needs Pillow and the Ink Free font.
- `fixtures/`: the answer key, the three sketches and the hand-written replies.
- `tests/`: 28 offline tests.
- `demo.ps1`: the offline demo.

This public copy leaves out the live vision client, its run records, the Mermaid drawing tool and its local copy of the Mermaid library, the clip tool, and the saved output from the series.
