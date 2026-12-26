"""The request text the series sent with each sketch.

This public copy does not send it. The saved replies in fixtures/replies were written by hand from the answer key, so the
check and the score can be run and read without a model.
"""

SYSTEM_PROMPT = "You convert whiteboard sketches to Mermaid flowchart code. Reply with the code only."
USER_PROMPT = """This picture is a whiteboard sketch of a flowchart. Write it as Mermaid flowchart code and follow these rules exactly.
The first line is: flowchart TD
Each box is one line: N1, N2, N3 and so on, in reading order, then the exact text inside the box in double quotes, for example N1["Drop-off"]
Each arrow is one line. Use N1 --> N2 when the arrow has no written label. Use N1 -- "text" --> N2 when it has a written label.
N1 is the box the arrow starts from, and N2 is the box it points to.
Copy box and arrow text exactly as written, including question marks. Do not add boxes or arrows that are not drawn.
Reply with the Mermaid code only: no code fence, no comments, no explanation."""
