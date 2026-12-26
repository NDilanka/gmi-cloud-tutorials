# 03 Thumbnail Revision Check

Sponsored by GMI Cloud.

This example checks a revised thumbnail before it goes live. It finds the pixels that changed between a before image and an after image. Then it asks a model whether any change could hurt the thumbnail: text too small to read, a badge over a face, or low contrast. A flag counts only when its box overlaps a region that really changed.

This folder runs offline. It makes no model calls and needs no API key.

## What is real and what is not

- The five pairs in `inputs/pairs` are synthetic. The thumbnail, its title and the channel name are invented. The face is a cartoon.
- Pair 01 is a re-saved PNG with no visible change. Pair 02 is a 5% brightness change. Both are controls, so nothing should be flagged on them. Pairs 03 to 05 are planted problems: a shrunk title, a badge over the face, and lower contrast.
- The replies in `fixtures/replies` are synthetic. They were written by hand from the answer key, not produced by a model. They test the replay and scoring logic, so a 3 of 3 result here does not measure how well a model performs.
- The original model runs from the series are historical. They are not reproduced here.

## The request text

The series sent this system message, with the before and after images, for each pair. The text is copied from `thumb_check/prompt.py`. The changed boxes come from the pixel diff.

System:

```text
You check a thumbnail revision for problems a viewer would see. Reply with JSON only, with no code fence and no commentary.
```

User text for pair 03, where the box comes from the diff:

```text
Image 1 is the thumbnail before the revision. Image 2 is the thumbnail after it. Both are 1280 by 720 pixels.
These changed areas, on image 2 as [x1, y1, x2, y2], are the only places where a change was measured:
- [64, 224, 800, 416]

Check for three kinds of problem: text too small to read at phone size, a badge or shape covering a face, and lower contrast between text and background. For each problem, return an object with "type" (text_unreadable, face_covered, low_contrast, or other), "box" ([x1, y1, x2, y2] on image 2), and "reason" (one short sentence). Reply with {"flags": [...]}, or {"flags": []} if nothing is at risk.
```

## How the data flows

1. `pairs` draws the base thumbnail and its changed versions with Pillow (`thumb_check/pairs.py`), and writes `inputs/pairs/manifest.json`. On Windows with Arial installed, this reproduces the committed PNGs byte for byte. Without Arial, Pillow's built-in font is used and the pictures change.
2. `diff` sets the noise threshold from the re-saved control pair. The largest channel difference there is 7, so the threshold is 8. The image is cut into 32-pixel cells. A cell counts as changed when at least 16 of its pixels differ by more than the threshold. Touching changed cells merge into one box (`thumb_check/diff.py`). Annotated PNGs go to `out/diff/`.
3. The model step is not run here. The before and after images and the boxes go to the model with the request text above.
4. `replay` reads each pair's saved reply from `fixtures/replies`. It parses the reply, and `parse_flags` removes one outer code fence if there is one. It keeps only the flags whose box overlaps a changed box, and counts the rest as dropped (`thumb_check/score.py`).
5. `score` counts a planted pair as a hit when a kept flag has the expected type. It counts kept flags on the control pairs as false alarms.

Results from the clean run, using the synthetic replies:

| Pair | Kind | Change | Changed boxes | Flags in reply | Kept | Dropped |
| --- | --- | --- | --- | --- | --- | --- |
| pair_01 | control | re-saved PNG | 0 | 0 | 0 | 0 |
| pair_02 | control | brightness +5% | 3 | 1 | 0 | 1 |
| pair_03 | planted | title shrunk | 1 | 1 | 1 | 0 |
| pair_04 | planted | badge over face | 1 | 1 | 1 | 0 |
| pair_05 | planted | lower contrast | 1 | 1 | 1 | 0 |

Pair 02 is a control with changed boxes, because a 5% brightness change is above the threshold. The synthetic reply for it flags a spot away from every change, so that flag is dropped. The score is 3 of 3 planted problems hit, with 0 kept flags on the controls.

## Run it offline

Use Windows PowerShell 7 and Python 3 with Pillow 10.1 or newer. This was tested with Python 3.14.3 and Pillow 12.2.0 on Windows 11. On other systems, use `python3` in place of `py -3`.

```powershell
.\demo.ps1
```

The demo runs the 15 unit tests, draws the pairs, runs the diff, replays the saved replies and scores them. Its output goes to `out/`, which is not part of the repository.

Or run the steps one at a time:

```powershell
py -3 -m unittest discover -s tests -t . -v
py -3 -m thumb_check pairs
py -3 -m thumb_check diff
py -3 -m thumb_check replay
py -3 -m thumb_check score
```

## What a clean run showed

- Unit tests: 15 ran, all passed. They cover the pixel diff, the scoring, and the replay.
- Pairs: the regenerated PNGs and manifest matched the committed files byte for byte (SHA-256 check).
- Replay and score: the results in the table above. 3 of 3 planted problems were hit, and 0 kept flags fell on the controls.

## What the checks do not cover

- Whether a model finds these problems. The replies are fixtures, and this folder makes no model call.
- Real thumbnails or real viewers.
- Other images. The threshold here comes from one re-saved control pair.

## Folder layout

- `thumb_check/`: the pairs, the pixel diff, the request text, the scoring and the command line.
- `inputs/pairs/`: five synthetic pairs and their manifest.
- `fixtures/replies/`: synthetic replies for the answer key.
- `tests/`: 15 offline tests.
- `demo.ps1`: the offline demo.

This public copy leaves out the live model client, its usage tracking, the clip tool and the commands that used them.
