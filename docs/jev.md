# Meet Jev

Most AI models you've used write text. Jev, made by [TypeSafe](https://typesafe.ai), doesn't write anything. You give it some
material and a list of questions, and it answers with numbers.

That suits a map. A program can't draw an arrow from "these two seem quite related". It can draw one from 0.93.

Everything on this page is real: the questions are the ones Marauders-map asks, and the answers are the ones saved in my map of
[nine physics books](books.md).

## What goes in: the state

Jev calls the material the **state**. Marauders-map sends it as JSON, which is text with labels. This is the smallest one:

```json
{
  "name": "Wave function",
  "example": "this wave function gives us the probability of finding the particle at a certain place at a given time. 1.3.1 WAVE FUNCTION AND PARTICLE PROBABILITY DENSITY"
}
```

The program took the name from a book. The example is from the passage that uses the name most.

## What goes in: the question

With the state goes at least one question. It is JSON, too:

```json
"idea": {
  "type": "noul",
  "instructions": "Is `name` the name of an idea that a student of this subject has to learn?",
  "criteria": {
    "true": "A concept, law, quantity, method or effect that could have its own entry in a textbook's index, such as 'natural selection', 'angular momentum' or 'supply and demand'",
    "false": "An everyday word, a person, an object in an example, a piece cut out of a longer name, or words that only happen to stand together, such as 'large value' or 'time along'"
  }
}
```

- `noul` is Jev's name for a yes-or-no question.
- `instructions` is the question. Words in backticks, such as `` `name` ``, point to a label in the state.
- `criteria` say what counts as a yes and what counts as a no. They are optional, and worth writing.

## What comes out: a number

One question, one number from 0 to 1. It is the probability that the answer is yes.

| Name | Is it an idea? |
|---|---|
| Wave function | 0.99 |
| Black hole | 0.97 |
| Light | 0.59 |
| Higher | 0.03 |

Near 0.5, Jev can't tell. It does **not** mean "half true". Marauders-map counts 0.6 and more as a yes, so it keeps *Black hole* and drops *Light*.

## The four questions

Marauders-map asks four kinds of question. The [appendix of the white paper](paper/index.md#appendix-a-the-questions-word-for-word) has all of them word for word.

| What Jev gets | What it is asked | What it answers |
|---|---|---|
| A name and an example | Is it an idea that a student has to learn? | 1 number |
| Two names, each with an example | Do they name the same idea? | 1 number |
| An idea and up to five passages | Does this passage explain what the idea is? | 1 number for each passage |
| Two ideas and up to three passages, with book and section | Does the first have to come before the second? The second before the first? Do the passages show it? | 3 numbers |

### Several questions at once

This is the last kind. The state holds the two ideas and the passages:

```json
{
  "a": "Gravity",
  "b": "Black hole",
  "passages": [
    {
      "book": "Crowell Special Relativity",
      "section": "4.1 Ultrarelativistic particles",
      "text": "... Gravity is a universal attraction between things that have mass ..."
    },
    { "book": "...", "section": "...", "text": "..." },
    { "book": "...", "section": "...", "text": "..." }
  ]
}
```

Each `text` is a whole passage of 200 words. I shortened them here. Three questions go with it, and three numbers come back:

| Question | Answer |
|---|---|
| Does a student have to understand `a` before `b` can make sense? | 0.93 |
| Does a student have to understand `b` before `a` can make sense? | 0.01 |
| Do `passages` show how `a` and `b` depend on each other? | 0.98 |

So the map says: learn *gravity* before *black hole*.

Jev answers each question separately, so one answer never influences another. It also remembers nothing: the next request starts from zero. If something
matters, it has to be in the state.

## Where Jev is weak

TypeSafe publishes a [list of weaknesses](https://docs.typesafe.ai/model-jaggedness). Marauders-map is built around it.

| Weakness | What Marauders-map does |
|---|---|
| Long material with parts that don't matter | It sends at most five passages of 200 words |
| Questions that need several steps of thinking | Each question asks one thing about two ideas at most. Code puts the answers together |
| Counting and arithmetic | Code does all of it |
| Taking words literally | The criteria say what counts as yes and no |

It can still be wrong. That is why every arrow in the app shows the pages behind it.

**Always the same version.** A new version of a model can give other numbers. Marauders-map always asks for `jev-1.16.0` by its full name.

## Limits and cost

| | |
|---|---|
| Length | 64,000 tokens for a request; 32,000 for the material plus any one question |
| A request from Marauders-map | 470 to 2,150 tokens on average, depending on the question |
| Price until 31 December 2026 | $0.021 per million tokens |
| Price from 1 January 2027 | $0.042 per million tokens |
| Answers | Free |

A **token** is a piece of a word, on average about four characters of English. For my nine books, the program sent about 20,000 requests with 24.8 million tokens.

The prices and limits are from [TypeSafe's documentation](https://docs.typesafe.ai), read on 26 December 2026. They change, so check again before
you rely on them.

## Try it

This script asks the question from the top of the page, about two names. You need a [TypeSafe key](install.md#3-a-key-for-jev) in a file named `.env`.
Save the script as `ask_jev.py` in the same folder:

```python
--8<-- "examples/ask_jev.py"
```

It needs two Python packages, best in a virtual environment:

```bash
python3 -m venv jev-env
```

```bash
jev-env/bin/pip install typesafe-sdk python-dotenv
```

```bash
jev-env/bin/python ask_jev.py
```

When my map was built, Jev's answers to these same two requests were 0.99 and 0.03. Then change something and see what moves:

1. Change the name `Higher` to `Orbit`, and keep the example. Does the number rise?
2. Remove `criteria`. Is Jev less sure?
3. Put in a name and a sentence from a book of your own.

!!! warning "Keep your key private"
    Anyone who has your key can spend your money. Never put it in a script, in a screenshot or on GitHub.

Next: the [white paper](paper/index.md) explains what the program does with all these numbers.
