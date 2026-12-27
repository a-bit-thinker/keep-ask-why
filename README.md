# Keep Ask Why

What if an AI had just one job, to keep asking why? This little notebook asks seven follow-up questions at a time. Pick one, write down what you noticed, and see where it leads. You can always go back and take a different path.

[Download the offline notebook](https://github.com/a-bit-thinker/keep-ask-why/releases/download/v1.0.0/index.html) · [Download the Python tool](https://github.com/a-bit-thinker/keep-ask-why/releases/download/v1.0.0/why.py)

> Why can the same words, “It’s cold in here,” prompt one person to close a window and another simply to agree?

Perhaps only one listener heard a request. Or perhaps they both heard it, and only one felt it was their place to act. What would you ask them **before** deciding what they understood?

The [window example](questions/window.json) follows both possibilities. One branch asks about being a guest in somebody else’s home. The other asks where the speaker was looking. The observations in that example are imagined.

## Start in a browser

Open the downloaded `index.html` in a modern browser. You can try an example, add an observation, return to an earlier question and explore a different path. Use **Save JSON** before closing the page, then **Open JSON** to continue later. Each download includes the completed turns in the selected notebook. Drafts stay in the tab. The file works offline, without a server or an account. The browser uses English templates and includes all four examples.

Other starting points include [a sleeping seed](questions/seed.json), [a repaired cup](questions/cup.json) and [a crowd of drummers](questions/drums.json). The same comparisons can help with an experiment or a childhood question. You decide which parts can be tested and which parts you want to leave open.

## Start in a terminal

Download [why.py](why.py) or clone the repository. The offline command uses Python 3.10 or newer, with no third-party dependencies.

```sh
git clone https://github.com/a-bit-thinker/keep-ask-why.git
cd keep-ask-why
python3 why.py ask "Why do I recognize a melody played on a different instrument?"
```

Save one question, then take two different paths from it. Use a new output filename for each new notebook. This keeps the source intact.

```sh
mkdir -p notebooks
python3 why.py ask "Why does the room sound louder at night?" -o notebooks/start.json
python3 why.py follow notebooks/start.json compare \
  --note "The refrigerator sounds loudest just after the traffic dies down." \
  -o notebooks/first.json
python3 why.py follow notebooks/first.json rival --parent 1 \
  --note "The refrigerator also starts running more often at night." \
  -o notebooks/both.json
python3 why.py read notebooks/both.json
```

The browser and the command line share the same file format. Use `-` in place of the seed or note to read text from standard input. Without `-o` the command prints its questions without saving a notebook. Installing with `python3 -m pip install .` also provides the `keep-ask-why` command.

## Ask an AI for the next questions

With an installed, signed-in [Codex CLI](https://developers.openai.com/codex/noninteractive/), add `--codex` to `ask` or `follow`. Each command requests **one** set of questions. You decide whether to continue. The offline mode uses templates. The model mode can tailor the wording and comparisons to the example.

```sh
mkdir -p notebooks
python3 why.py follow questions/window.json compare --parent 1 \
  --note "Both listeners later said that they heard a request." \
  --codex -o notebooks/window-test.json
```

Optional `--model` and `--effort` select a model and reasoning effort available to your account. These requests can use your Codex allowance. The notebook records whether a turn came from the model, an offline prompt or an example.

**Privacy.** The browser and default CLI work locally. Choosing `--codex` sends the starting text and, for a follow-up, the selected question, its direction and your new note to the model alongside the question-writing instructions. Other branches are omitted. The CLI starts in a temporary directory with read-only execution, disabled shell tools and web search, and asks for an ephemeral session. This does not imply zero retention by a provider. Use offline mode for sensitive material. Never publish notebooks containing personal observations unless you intend to share them.

## Seven ways to keep asking

| Direction | What changes |
| --- | --- |
| `clarify` | Replace a vague word with an example. |
| `rival` | Consider a different explanation for the same observation. |
| `compare` | Find cases where the explanations make different predictions. |
| `support` | Ask where a promising idea might stop working. |
| `surprise` | Let contrary evidence change the next question. |
| `unclear` | Identify what was missing from the comparison. |
| `open` | Carry forward what a measurement cannot settle. |

A question can contain a mistaken assumption. Check it before acting on it. The validator checks the structure, distinctness and question endings. It cannot establish that a premise is true.

## Files and checks

A [notebook](questions/window.json) has `format` set to `keep-ask-why/1`, a `seed` and an ordered `turns` array. Turn numbers start at one. The first turn has null `parent` and `via` fields and an empty `note`. Every later turn names an earlier parent, a direction on that parent and a new observation. Each turn includes `source` and all seven `questions`. Possible branches can be compared without treating imagined outcomes as facts.

```sh
python3 why.py check questions/*.json
python3 tools/embed_examples.py --check
python3 -m unittest discover -s tests
```

After editing the examples, run `python3 tools/embed_examples.py` to refresh the offline file. The tests exercise the offline path, file validation, branch isolation and a simulated Codex response. They require no account and make no model calls. The three turns in the window example were created with Codex and reviewed for this release. Other examples were written with AI assistance.
