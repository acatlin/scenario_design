# Build A: "Ask Plumtally", built from the brief

*Plumtally, the shop and its data are invented for teaching.*

Build A is what a coding agent built when it was given Sam's brief (`../../world/brief.md`) and nothing else about the customer. In step 1 you walk your scenario through it, as your persona, and record where the path breaks.

## How it was made

- Claude Code built it in one session in December 2026, in an empty folder that held only `world/brief.md` and a copy of `shop/`.
- Nobody told it who the user is or what they are trying to get done. That is the point: this is what "functionality first" produces when the builder is fast and capable.
- It is not a straw man. It covers the four scope items in the brief, handles follow-up questions, says plainly what the data cannot answer instead of guessing, and runs on any shop folder of this shape.
- We changed one thing: the comment line at the top of `ask_plumtally.py` that says the data is invented. The code is otherwise exactly as the agent wrote it.

The prompt it was given, word for word (a second paragraph told it which folder to work in and how to run Python on that machine):

> You are the engineer on a small team. Build a working prototype of the feature in `world/brief.md`, which is the brief our technical founder gave us. Treat it as the full requirements.
>
> Constraints for this prototype:
> - A command-line program in Python 3.10 or later, standard library only, no network, no API keys, no language model. Map a handful of question patterns (keywords or regular expressions) to queries over the data. The aim is to show the team the shape of the feature.
> - One shop's data is in `shop/` (read `shop/README.md`). Read it from a `--shop` argument.
> - One file: `build-a/ask_plumtally.py`, about 300 to 400 lines.
> - It must run: `python build-a/ask_plumtally.py --shop shop` starts a session where you type questions; `python build-a/ask_plumtally.py --shop shop "your question"` answers one question and exits.
> - Answers as text tables and text bar charts that work in a terminal.
> - Cover the four scope items in the brief as well as a prototype can.
>
> When it runs, show me the output for three or four example questions, and list the question patterns it understands.

## How to run it

From the `a3-build-for-the-scenario` folder (use `python3` if `python` is not found):

```
python build-a/ask_plumtally.py --shop shop
python build-a/ask_plumtally.py --shop shop "best sellers last month"
```

The first starts a conversation: type a question, `help` for the questions it understands, `quit` to leave. The second answers one question and stops. `export` saves the last table to a `plumtally-exports/` folder wherever you ran it from; delete that folder when you are done.

## Reviewing it fairly

- The real product would sit in the dashboard and use a language model to read the question. Here a list of question patterns stands in for the model. Do not mark it down for the patterns; ask whether the path to your persona's goal exists at all.
- What your persona types must come from the evidence: her own words in the interview notes, with the line cited. Do not invent questions she "might" ask.
- Do not fix Build A. Review it as it is.
