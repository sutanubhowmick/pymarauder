---
title: White paper
description: How Marauders-map turns a folder of books into a path to what you want to learn, in simple terms. Ideas, arrows, one AI model that answers with numbers, and a small agent that looks again.
citation:
  title: "Marauders-map: a path through your books to what you want to learn"
  author: "Bhowmick, Sutanu"
  date: 2026/12/26
  pdf: marauders-map-white-paper.pdf
  draft: false  # true hides the page from search engines and leaves out the citation tags
---

# Marauders-map: a path through your books to what you want to learn

<div class="authors">
<strong>Sutanu Bhowmick</strong><br>
Independent researcher<br>
<a href="https://orcid.org/0000-0001-9350-4803">ORCID 0000-0001-9350-4803</a> ·
<a href="mailto:sutanu@sutanubhowmick.com">sutanu@sutanubhowmick.com</a> ·
<a href="https://scholar.google.com/citations?user=-pgkA6MAAAAJ">Google Scholar</a><br>
White paper, version 1.1, December 2026. Describes pymarauder 0.1.0
</div>

<!-- web only -->
[Download the PDF](marauders-map-white-paper.pdf)
<!-- end -->

## Summary

You want to understand black holes. You have nine good books, almost two thousand pages. Where do you start? The page about black
holes speaks of curved spacetime. The page about curved spacetime needs spacetime. Every book has its own order, and none
was written for your question.

**Marauders-map** is a free, open-source program that finds a way through. You give it a folder of books about one subject. It finds the
ideas in them and works out which ones have to come first. Then you choose what you want to learn, and it shows you a
path. Each step opens your own book at the page that explains it.

It uses one AI model, **Jev**. Jev can't write. It reads a few passages and answers a question with a number. This paper shows
what goes into the model, what comes out, and how plain code turns 50,000 such numbers into a map. It also shows what the
program gets wrong.

| At a glance | |
|---|---|
| What goes in | A folder of PDF books about one subject |
| What comes out | A path to the idea you choose, with book, section and page for every step |
| What it is made of | One AI model that answers with numbers, a simple search, and some code |
| Example in this paper | Nine physics books, 1,976 pages |
| The map | 1,300 ideas and 2,748 arrows |
| Ideas with a page that explains them | 1,105, or 85% |
| Cost of the map | $1.04, once. Reading costs nothing |
| Not known | What share of the arrows is right. I haven't tested that |
| Licence | Apache 2.0, free to use and change |

## 1. What Marauders-map is for

A search box is good when you know what you don't know. You type *black hole* and get the pages that mention it. It doesn't tell you
that you should read about spacetime first.

A chatbot can explain it to you. But then you read the chatbot's words. You can't always tell where they come from, or if they
are right.

Marauders-map does something else. It leaves the explaining to the books, and only tells you **what to read, and in which order**.

<figure>
<img src="idea.svg" alt="Nine books, with 108 to 354 pages each, go into Marauders-map. Jev judges if something is an idea, if it is explained, and which idea is first. Code does the reading, searching and ordering. Out comes a path: Spacetime, Curved spacetime, Gravity, Black hole, each with a book and a page.">
<figcaption><strong>Figure 1.</strong> What goes in and what comes out. The path is real, but shortened. Figure 16 shows all of it. Appendix C has the full titles of the books.</figcaption>
</figure>

**What it is not for.** It doesn't explain, summarize or test you. It doesn't know what you know already. And it needs books that explain
their ideas in words. A collection of tables or a novel won't give a useful map.

## 2. A map of ideas

### 2.1 Every book has its own order

Couldn't you just read one book from the start? You could. But a book follows the plan of its author, and books don't agree.

<figure>
<img src="orders.svg" alt="Where four books first mention four ideas. Spacetime comes at the start of all four. Black hole is first mentioned at 12% of Crowell, at the very start of Taylor and Wheeler and of Hayman, and at 36% of Kinney. Relative acceleration comes at 8% in Taylor and Wheeler, 71% in Hayman and 21% in Kinney.">
<figcaption><strong>Figure 2.</strong> Where four books first mention the same ideas. Crowell's book never uses the words <i>relative acceleration</i>.</figcaption>
</figure>

Two of the books name black holes on their first pages, long before they explain them. So the place of a word in a book is only a hint. To
know what has to come first, someone has to **read**.

### 2.2 Ideas and arrows

A map of ideas has two parts. The **ideas** are the places. An **arrow** goes from one idea to another and means: *learn this one first*.

> Spacetime → Curved spacetime → Gravity → Black hole

Such a map is called a **knowledge graph**. Computers have used them for a long time, and researchers have tried to find these *first this, then that* arrows
automatically for years. Two well-known studies did it with Wikipedia [1] and with online courses [2]. Here the arrows come from your own books.

### 2.3 Three judgments, many times

Suppose a patient friend makes the map for you by hand. They would need to answer only three kinds of question:

1. Is this an idea at all, or just a word?
2. Does this passage explain the idea, or only use it?
3. Of these two ideas, which has to come first?

None of them is hard. A student who reads the passage can answer in a few seconds. The trouble is the number. For nine books, there are about 20,000
requests like this, with 50,000 single answers. At ten seconds for each answer, that is about 140 hours.

So the job needs a reader that is quick, cheap and never bored. It doesn't need a great thinker.

## 3. A model that answers with numbers

### 3.1 Fast and slow thinking

In his book *Thinking, Fast and Slow* [3], the psychologist Daniel Kahneman describes two ways of thinking. **System 1** is fast. You see a face and
know at once that it is angry. **System 2** is slow. You need it to work out 17&nbsp;×&nbsp;24.

The company TypeSafe makes an AI model called **Jev**, and calls it a **System One model** [4]. The name comes from there. Jev makes quick judgments. You give it some material
and a list of questions, and it answers each one with a number. It writes no text, and it doesn't explain itself.

Who does the slow thinking? That was done once, before the map was made: which questions to ask, when to believe an answer, and what
to do with it. It is now fixed in the program. The fast model then applies it 20,000 times.

### 3.2 What goes in

Jev calls the material the **state**. It is written as JSON, which is just text with labels. This is a real one:

```json
{
  "name": "Wave function",
  "example": "this wave function gives us the probability of finding the particle at a certain place at a given time. 1.3.1 WAVE FUNCTION AND PARTICLE PROBABILITY DENSITY"
}
```

The program found the name in the books and doesn't know if it is an idea. The example is the text around the name, from the passage that uses it most. Here
that is Idema's book on quantum mechanics. The heading in the middle was on the page, and the program took it along.

With the state goes a question:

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

`noul` is Jev's name for a yes-or-no question. The `criteria` say what counts as a yes and what counts as a no. Notice that the examples come from biology, physics and
economics. The question never says that the books are about physics, so it should work for other subjects too.

### 3.3 What comes out

One question, one number. It is the chance, in Jev's view, that the answer is yes:

| Name | Is it an idea? |
|---|---|
| Wave function | 0.99 |
| Black hole | 0.97 |
| Light | 0.59 |
| Higher | 0.03 |

Near 0.5, Jev can't tell. It doesn't mean that something is half an idea.

A number is less than an explanation, but a program can use it. It can compare two numbers. It can take an average. And it can notice that an answer is
unclear, and go to look for more. Section 7 is built on that.

### 3.4 What Jev is bad at

TypeSafe publishes a list of Jev's weaknesses [5]. The program is built around it.

| Jev is weak at | So the program |
|---|---|
| Long material with parts that don't matter | sends at most five passages of 200 words |
| Questions that take several steps of thinking | asks one simple thing at a time, and puts the answers together in code |
| Counting and arithmetic | does all of it in code |
| Words that can be read in two ways | writes down what counts as yes and as no |

Jev also remembers nothing from one request to the next. Everything it should know has to be in the state.

## 4. From books to passages

A PDF knows where each letter stands on the page, but not what a chapter is. The first step is dull and important. A free tool, poppler, takes out the text. Then the
program cleans it. It joins words that were split at the end of a line, and removes the title and page number that repeat on every page. It also skips the pages that
explain nothing: the table of contents, the index and the lists of references.

Then it cuts each book into **passages** of 200 words, about half a page.

<figure>
<img src="passages.svg" alt="Two pages of a book, 41 and 42, are cut into three passages of 200 words. The second passage begins on page 41 and ends on page 42. Neighbouring passages share 40 words.">
<figcaption><strong>Figure 3.</strong> Passages overlap by 40 words. If a sentence is cut in two at the end of one passage, it is usually whole in the next.</figcaption>
</figure>

Why 200 words? One sentence is often too little to explain an idea. A whole chapter explains many ideas at once, and says nothing about *where*. Half a page is about the size of
one explanation.

Each passage remembers its book, its first and last page, and its section. Sections come from the bookmarks in the PDF. If there are none, the program looks for lines
such as *1.4 The Lorentz transformation*. So when Jev says that a passage explains an idea, the program knows where to open the book.

The nine books give 5,072 passages.

## 5. Finding the ideas

### 5.1 Collecting names

Which words could be ideas? The books help:

- the **index** at the back lists what the author found important;
- the **bookmarks** name the chapters and sections;
- **two or three words that come up again and again** in one book, at least eight times, are often a name, such as *path integral*;
- a **single word inside at least four of these names** is often an idea itself. *Qubit* is in *qubit state*, *two-qubit system* and others.

A name must come up in at least four passages. Otherwise there is too little to read about it. That leaves 1,881 names. No AI was needed so far, and it shows: the list has
*spacetime* in it, but also *preliminary*.

### 5.2 Is it an idea?

Now Jev gets the question from section 3.2, once for each name.

<figure>
<img src="names.svg" alt="Left: most of the 1,881 names get an answer above 0.95. Those below the limit of 0.6 are dropped, such as Application, Detail, Einstein, Higher and Preliminary. Right: 1,881 names, 1,385 of them ideas, 1,300 after joining.">
<figcaption><strong>Figure 4.</strong> Jev's answers about 1,881 names. Few are near the middle, so most of the time Jev is sure.</figcaption>
</figure>

The limit is 0.6. Of the 1,881 names, 1,385 pass. Not every decision is good. *Light* got 0.59 and is not on the map, which is a pity in books on relativity.

### 5.3 Words as numbers

Taylor and Wheeler mostly write *Lorentz contraction*. Hayman writes *length contraction*. It is one idea, and you should learn it only once. How can a program notice that?

Asking Jev about every pair of ideas would mean 958,420 questions, far too many. So a simple search first finds ideas that are used in the same kind of passage. It has three
steps: count words, make the table narrow, and compare. The next pages take them one at a time, because word counts and vectors are used in many search programs.

**Step 1: count words.** Imagine a large table. Each passage is a row, and each word is a column. In the cell where they meet stands how often the word comes up in the passage. Small words such as *the* are left
out, and so are words that come up in fewer than three passages. That gives 5,072 rows and 6,944 columns.

<figure>
<img src="table.svg" alt="Six passages and eight words, twice. On the left, how often each word comes up: black and hole 4 times each in Crowell 39, qubit 20 times and gate 4 times in Levy 57. On the right, the values made from these counts, such as 0.42 for qubit and 0.27 for gate. Most cells are 0.">
<figcaption><strong>Figure 5.</strong> A tiny corner of the real table: 6 of 5,072 rows and 8 of 6,944 columns. Each row is named after the book and the page where the passage starts.</figcaption>
</figure>

The counts on the left are not used as they are. Three things happen to them:

**Rare words count more.** Common words say little about a passage. So each word gets a weight:

<p class="eq"><math display="block"><mi mathvariant="normal">weight of a word</mi><mo>=</mo><mi>ln</mi><mo>(</mo><mn>1</mn><mo>+</mo><mfrac><mtext>all passages</mtext><mtext>passages with this word</mtext></mfrac><mo>)</mo></math></p>

*Energy* is in 1,222 of the 5,072 passages. Its weight is ln(1 + 5,072 / 1,222) = 1.64. *Gate* is in only 51. Its weight is ln(1 + 5,072 / 51) = 4.61, almost three times as much.

**Repeating a word helps less and less.** The first *qubit* tells you what a passage is about. The twentieth adds little. So the count goes through a logarithm, too:

<p class="eq"><math display="block"><mi mathvariant="normal">value</mi><mo>=</mo><mi>ln</mi><mo>(</mo><mn>1</mn><mo>+</mo><mi mathvariant="normal">count</mi><mo>)</mo><mo>×</mo><mi mathvariant="normal">weight of the word</mi></math></p>

**Every row gets the same length.** The length of a row is the root of the sum of its squares, as in Pythagoras' theorem. Each row is divided by its length. Then a passage with many different words doesn't count more than one with few.

You can see the result in the last row of figure 5. *Qubit* comes up five times as often as *gate*, but its value is only about one and a half times as large.

Nearly all of the table is empty. It has 35 million cells, and 99.3% of them are 0. A passage uses only about 48 of the 6,944 words.

### 5.4 From 6,944 columns to 150

Why not compare the rows as they are? Look at five real passages and five words, on the left of figure 6. Taylor and Wheeler have a word of their own, *momenergy*, for momentum and energy together. Their passage on page 256 says *momenergy* eight times, but never *momentum* or *energy*. The one on page 237 says *momentum* and *energy*, but never *momenergy*. Both are about the same thing. Yet the two rows have no word in common, just as if one of them were about quantum computers.

<figure>
<img src="mini.svg" alt="A table of five passages and five words, times a table of two recipes, gives two numbers for each passage. Taylor and Wheeler 256 has 8 times momenergy. Taylor and Wheeler 240 has 4 times each momenergy, momentum and energy. Taylor and Wheeler 237 has 2 times momentum and 2 times energy. Levy 54 has qubit 10 and gate 8, Levy 83 has qubit 4 and gate 10. Recipe 1 is 0.91, 0.29, 0.29 for the first three words, and recipe 2 is 0.63 and 0.77 for qubit and gate. The results are 7.3, 6.0 and 1.2 for number 1, and 12.5 and 10.3 for number 2.">
<figcaption><strong>Figure 6.</strong> From five columns to two. To keep it simple, this example uses plain counts. The program uses the values from section 5.3.</figcaption>
</figure>

The passage on page 240 helps. It uses all three words, so they seem to belong together. In the same way, *qubit* and *gate* come up together in Levy's book. So two numbers can do the work of five columns, one for each group of words:

<p class="eq"><math display="block"><mi mathvariant="normal">number 1</mi><mo>=</mo><mn>0.91</mn><mo>×</mo><mi mathvariant="normal">momenergy</mi><mo>+</mo><mn>0.29</mn><mo>×</mo><mi mathvariant="normal">momentum</mi><mo>+</mo><mn>0.29</mn><mo>×</mo><mi mathvariant="normal">energy</mi></math></p>

<p class="eq"><math display="block"><mi mathvariant="normal">number 2</mi><mo>=</mo><mn>0.63</mn><mo>×</mo><mi mathvariant="normal">qubit</mi><mo>+</mo><mn>0.77</mn><mo>×</mo><mi mathvariant="normal">gate</mi></math></p>

I'll call such a line a **recipe**. It says how much of each word goes into the new number. Try it with page 240, where each of the three words comes up 4 times: 0.91 × 4 + 0.29 × 4 + 0.29 × 4 = 6.0. The right side of figure 6 has the results for all five passages.

Now compare pages 256 and 237 again. Both have only a first number, and 0 for the second. They point the same way, although they still share no word. The passages from Levy's book point another way.

Where do the recipes come from? From the table alone. Square all its numbers and add them up. Of all possible pairs of recipes, these two keep the largest part of that total: 88%.

The program does the same with the whole table. A recipe then has 6,944 numbers, one for each word, and the program looks for the 150 recipes that together keep as much of the table as possible. This method is from 1990 and is called **latent semantic analysis** [6]. *Latent* means hidden: the recipes bring out the topics that are hidden behind the words. In matrix notation, it is one multiplication for all passages:

> vectors = table × recipes

<figure>
<img src="squeeze.svg" alt="Drawn to scale: a wide table of 5,072 passages by 6,944 words, times a very narrow one of 6,944 words by 150 recipes, gives a very narrow one of 5,072 passages by 150 numbers. 141 megabytes become 3.">
<figcaption><strong>Figure 7.</strong> The same for the whole table, drawn to scale.</figcaption>
</figure>

The program then gives each row length 1 again. Such a row of 150 numbers is the passage's **vector**. A vector is nothing more than a list of numbers in a fixed order.

What do the 150 numbers mean? Nobody chose them, but you can look at the recipes. Figure 8 shows two. The second number goes up with *state* and *operator*, and down with *frame*, *event* and *rocket*. So it separates quantum physics from special
relativity. The third goes up with *tensor* and *metric*, the words of general relativity.

<figure>
<img src="plane.svg" alt="Left: the strongest words in the recipes of number 2 and number 3. Number 2 has state, operator, quantum, function, matrix and basis on one side, and frame, event, rocket, meter, speed and light on the other. Number 3 has tensor, coordinate, vector, metric, derivative and covariant on one side, and state, energy, electron, quantum, particle and spin on the other. Right: all passages placed by these two numbers. Special relativity lies to the left, general relativity at the upper right, quantum mechanics at the lower right, quantum fields between them.">
<figcaption><strong>Figure 8.</strong> Two of the 150 numbers. On the left, the six strongest words at each end of their recipes. On the right, every dot is a passage, placed by its second and third number. Blue marks the books of one field. The first number isn't shown, because nearly all words push it the same way.</figcaption>
</figure>

Nobody told the program that there are four fields. It only saw which words come up together. Most of the later numbers are harder to put into words than these two.

**What is kept, and what is lost?** The recipes keep what many passages share, and lose mostly what is special to a few. Together, the 150 numbers keep 28% of the table's total. For storing the books that would be too little, but for finding what belongs together, the shared part is the useful one. The two passages about momenergy show it. With all 6,944 words, their closeness is 0.07. With 150 numbers, it is 0.57. Section 5.6 explains how closeness is measured.

### 5.5 A quick way to find the recipes

How do you find the best 150 recipes? There is an exact way, the **singular value decomposition**, or SVD. For this table it takes 62 seconds on my laptop. It finds all 5,072 possible recipes, and then you throw away all but 150.

The program uses a quicker way [7]. It starts with a guess and improves it:

1. **Start with random recipes.** Take 170 of them, 20 more than needed, to be safe. Each one is 6,944 random numbers.
2. **Send them through the table and back.** First work out which number each passage gets from a recipe. Then make a new recipe from the passages: a word counts a lot if it is used in passages that got a large number.
3. **Keep them apart.** Without this, all recipes would turn into the same one, the strongest. So they are set at right angles to each other.
4. **Repeat.** Do steps 2 and 3 four times.
5. **Choose the best 150.** An exact SVD does that. It is fast now, because the table has only 170 columns left.

Why does step 2 help? You can follow it by hand with the table from figure 6. Start with a poor recipe, half *momenergy* and half *gate*. Written with length 1, that is 0.71 for each. The five passages then get the numbers 5.7, 2.8, 0, 5.7 and 7.1. Now go back to the words. *Qubit* comes up 10 times in Levy 54 and 4 times in Levy 83, so it gets 10 × 5.7 + 4 × 7.1 = 85. It wasn't in the recipe before. It comes in because it stands next to *gate*. Do this for all five words, bring the recipe back to length 1, and repeat:

| The recipe | momenergy | momentum | energy | qubit | gate |
|---|---|---|---|---|---|
| Start | 0.71 | 0 | 0 | 0 | 0.71 |
| After round 1 | 0.36 | 0.07 | 0.07 | 0.55 | 0.75 |
| After round 2 | 0.13 | 0.04 | 0.04 | 0.63 | 0.77 |
| After round 3 | 0.04 | 0.01 | 0.01 | 0.63 | 0.77 |
| Recipe 2 in figure 6 | 0 | 0 | 0 | 0.63 | 0.77 |

After three rounds, it is almost recipe 2. Words that come up together pull a recipe towards themselves, and with every round the strongest group pulls harder. That is also why step 3 is needed. A second recipe has to stay at a right angle to the first, so it can't find *qubit* and *gate* again. It finds the next group, which is recipe 1.

Figure 9 shows the same with the real table. On the left, a recipe for *energy* and *mass* starts nearly at a right angle to the best one. After four rounds, only 7 degrees are left. On the right are all 150 recipes. Random ones keep 2.3% of the table. After four rounds it is 28.0%, and no 150 recipes could keep more than 28.5%. The quick way takes a third of a second.

<figure>
<img src="quick.svg" alt="Left: a recipe for energy and mass, drawn as an arrow. It starts 85 degrees away from the best recipe and turns towards it in four rounds, to 75, 49, 20 and 7 degrees. Right: the share of the table that the 150 recipes keep is 2.3 percent at the start, then 21.8, 26.4, 27.6 and 28.0 percent. The best possible is 28.5 percent.">
<figcaption><strong>Figure 9.</strong> The quick way with the real table. On the left, two words only. Each grey dot is a passage, and the arrow is one recipe after each round. On the right, all 150 recipes and all words.</figcaption>
</figure>

In code, it is hardly longer than in words:

```python
rng = np.random.default_rng(0)
recipes = rng.standard_normal((6944, 170), dtype=np.float32)
for _ in range(4):
    scores = table @ recipes                      # what each passage gets
    recipes = table.T @ scores                    # and back to the words
    recipes, _ = np.linalg.qr(recipes)            # at right angles
_, _, best = np.linalg.svd(table @ recipes, full_matrices=False)
recipes = (recipes @ best.T)[:, :150]             # the best 150
vectors = table @ recipes                         # then length 1 for each row
```

The second line makes the random recipes. The 0 in the first line makes them the same each time, so the same books always give the same vectors.

### 5.6 Comparing two vectors

An idea gets a vector as well. It is the average of the vectors of all passages that use its name. Passages that use it often count more. Then it also gets length 1.

You can think of a vector as an arrow. With two numbers you can draw it on paper: so far to the right, so far up. With 150 numbers you can't draw it, but the maths is the same. To compare two arrows, multiply their numbers in pairs and add everything up:

<p class="eq"><math display="block"><mi mathvariant="normal">closeness</mi><mo>=</mo><msub><mi>a</mi><mn>1</mn></msub><msub><mi>b</mi><mn>1</mn></msub><mo>+</mo><msub><mi>a</mi><mn>2</mn></msub><msub><mi>b</mi><mn>2</mn></msub><mo>+</mo><mo>…</mo><mo>+</mo><msub><mi>a</mi><mn>150</mn></msub><msub><mi>b</mi><mn>150</mn></msub><mo>=</mo><mi>cos</mi><mo>(</mo><mi mathvariant="normal">angle</mi><mo>)</mo></math></p>

Try it with two numbers. The arrows (0.6, 0.8) and (0.8, 0.6) give 0.48 + 0.48 = 0.96, and they point almost the same way. The arrows (0.6, 0.8) and (0.8, −0.6) give 0.48 − 0.48 = 0, and they stand at a right angle. It is the cosine of the angle because all arrows have length 1.

<figure>
<img src="closeness.svg" alt="Left: the arrows of length contraction and Lorentz contraction stand at 34 degrees, those of length contraction and qubit at 82 degrees. Right: a table of closeness for seven ideas. The highest values are 0.94 for momentum-energy and momenergy, 0.83 for length contraction and Lorentz contraction, and 0.79 for black hole and neutron star. Qubit is far from all others.">
<figcaption><strong>Figure 10.</strong> Closeness as an angle, and as a table for seven ideas. On the left, both angles are measured from <i>length contraction</i>.</figcaption>
</figure>

Here is what the 150 numbers are good for. These are the same pairs of ideas, compared with the full rows of words and with the short vectors:

| Two ideas | With all 6,944 words | With 150 numbers |
|---|---|---|
| Nuclear force and Strong force | 0.39 | 0.73 |
| Gravitational force and Gravitational attraction | 0.46 | 0.77 |
| Length contraction and Lorentz contraction | 0.57 | 0.83 |
| Golden rule and Fermi's golden rule | 0.69 | 0.92 |
| Momentum-energy and Momenergy | 0.80 | 0.94 |
| Length contraction and Qubit | 0.11 | 0.14 |

Two names for one thing move close together, and *qubit* stays far away. The search has no dictionary. It learned from the books alone that *nuclear force* and *strong force* belong together, and that *momenergy* is about momentum and energy.

It isn't only these few. Take all 88 pairs that Jev later called the same idea. The one in the middle goes from 0.70 to 0.87. For all pairs of ideas, the one in the middle goes from 0.12 to 0.20.

### 5.7 The same idea, or only related?

Close doesn't mean the same. *Time dilation* is almost as close to *length contraction* as *Lorentz contraction* is, but it is another idea. So the search only suggests, and Jev decides. The search suggests the five closest others for each idea, if their closeness is at least 0.6. Jev gets both names with an example each, and has to say if they name the same idea:

| Two names | Closeness | Jev |
|---|---|---|
| Golden rule, Fermi's golden rule | 0.92 | 0.99 |
| Length contraction, Lorentz contraction | 0.83 | 0.96 |
| Gravitational force, Gravitational attraction | 0.77 | 0.90 |
| Nuclear force, Strong force | 0.73 | 0.83 |
| Length contraction, Time dilation | 0.82 | 0.01 |

The last row shows why both are needed. The closeness is high, because books explain the two effects side by side. Jev reads the examples and sees two different effects.

Joining two different ideas does more harm than listing one idea twice, so the limit is higher here: 0.8.

Of 4,770 pairs, few are the same. In the end 85 names disappear into others, and 1,300 ideas are left.

## 6. Finding the page that explains it

*Black hole* comes up in 75 passages. Most of them only use the word. You want the one that says what it is.

This is a well-known problem with a well-known answer. First **search** for a few passages, then let an AI model **read** them. The method is called **retrieval-augmented generation**, or RAG [8]. Usually, the
model then writes an answer. Marauders-map leaves out that last step. Jev only judges the passages, and you read them yourself.

### 6.1 Five passages from different books

For each idea, the search puts its passages in order. A passage ranks high if it is close to the idea's vector and uses the name often. It gets extra points if the name is in the title of its section, or if the book uses the word there for the
first time.

For *black hole*, the first three passages on the list are all from one section of Taylor and Wheeler. If Jev read only the top of the list, it would hear the same authors again and again. So the books take turns: the best passage
of each book comes first. Jev reads five and rates each one:

| Passage | Does it explain what a black hole is? |
|---|---|
| Taylor and Wheeler, page 304 | 0.08 |
| Kinney, page 158 | 0.06 |
| Hayman, page 115 | 0.18 |
| Crowell, page 39 | **0.99** |
| Álvarez-Gaumé and Vázquez-Mozo, page 128 | 0.01 |

The winner was only number 14 on the search's own list. Without the turns, Jev wouldn't have seen it in this look. Crowell writes that a black hole is a star that "has collapsed and become very dense, so that its gravity is too strong for anything ever to escape from it". The
other four mention black holes for another reason: a star that may be one, other kinds of them, the start of a chapter, a famous photo.

### 6.2 Looking again

What if none of the five explains it? Then the program looks again. It takes five other passages, and now prefers those that read like a definition, with words such as *is called* or *is defined*. It stays away from problems and exercises. After three looks it stops.

<figure>
<img src="looks.svg" alt="Of 1,300 ideas, 987 have a good page after the first look, 88 more after the second and 30 more after the third. 195 have none.">
<figcaption><strong>Figure 11.</strong> For how many of the 1,300 ideas Jev found a passage that explains them, with an answer of 0.6 or more.</figcaption>
</figure>

For 195 ideas, no passage is good enough. The list is interesting: *electron*, *electromagnetic field*, *frequency*. These books are for students, and they expect you to know such things. The app then says that no book seems to explain
the idea well, and shows pages that use it.

## 7. Which idea comes first?

This is the main question. It needs the most requests, and it is where the program behaves like an agent.

### 7.1 Which pairs to ask about

With 1,300 ideas there are 844,350 pairs. Asking about all of them would cost about $56, and nearly all would be pointless: *qubit* and *twin paradox* have nothing to do with each other.

If two ideas depend on each other, some passage should mention both. So the program asks only about ideas that share at least three passages. For each idea it picks the five it is most tied to, and four more common ones that it often meets. It
also asks about names inside names, such as *metric* and *inverse metric*. That leaves 7,963 pairs, less than one in a hundred.

### 7.2 An agent with a small job

For each pair, Jev reads three passages and answers three questions:

1. Does a student have to understand A before B can make sense?
2. Does a student have to understand B before A can make sense?
3. Do the passages show how A and B depend on each other?

The third one matters as much as the others. It lets Jev say: *I can't tell from this.* Then the program doesn't guess. It looks for something better to read.

<figure>
<img src="loop.svg" alt="Two ideas that share passages. Code picks three passages, Jev reads them and gives three numbers, and code checks if the answer is clear. If the passages don't connect the ideas, code picks pages that explain them. If the answer is in between, it asks another book first. If it is clear, or after three looks, the result is an arrow or no arrow, with the passages as proof.">
<figcaption><strong>Figure 12.</strong> The loop. Jev judges, and fixed rules decide what happens next.</figcaption>
</figure>

A program that acts, looks at the result, and chooses its next step from it is called an **agent** [9]. Most agents today use a large language model that plans in words. This one is smaller. The judgment comes from Jev and
the plan is a few lines of code. It can't have surprising ideas, but it can't wander off either. It always stops after three looks.

### 7.3 One real pair

Does *gravity* come before *black hole*? This is what happened when my map was made.

**First look.** The program picked three passages that mention both, from three books. Jev thought that gravity comes first, but the third answer was only 0.36. The passages mention both ideas and don't connect them.

**Second look.** So the program took the pages that explain the two ideas. It had found them in section 6. This is what Jev got, with the texts shortened:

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
    {
      "book": "Crowell Special Relativity",
      "section": "1.5 Triangle and Cauchy-Schwarz › 1.5.3 Two spacelike vectors spanning the light cone",
      "text": "star that has collapsed and become very dense, so that its gravity is too strong ..."
    },
    { "book": "Hayman General Relativity", "section": "...", "text": "..." }
  ]
}
```

<figure>
<img src="answers.svg" alt="First look, at Taylor and Wheeler 299, Hayman 115 and Álvarez-Gaumé 128: gravity first 0.73, black hole first 0.02, do the passages show it 0.36. Second look, at Crowell 86, Crowell 39 and Hayman 83: 0.93, 0.01 and 0.98.">
<figcaption><strong>Figure 13.</strong> Jev's real answers. After the second look, both the direction and the proof are clear.</figcaption>
</figure>

Now there are two sets of answers. The program takes an average, in which a look counts more if its passages showed more:

<p class="eq"><math display="block"><mfrac><mrow><mn>0.36</mn><mo>×</mo><mn>0.73</mn><mo>+</mo><mn>0.98</mn><mo>×</mo><mn>0.93</mn></mrow><mrow><mn>0.36</mn><mo>+</mo><mn>0.98</mn></mrow></mfrac><mo>=</mo><mn>0.88</mn></math></p>

In the same way, *black hole* first gets 0.01. An arrow needs at least 0.6, and must win by at least 0.15. This one does. The map gets an arrow from *gravity* to *black hole* with a strength of 0.88, and remembers the three
passages of the second look as its proof.

### 7.4 Does looking again change anything?

It does. For 2,009 pairs, one look wasn't enough. For 1,508 of these, the program looked a third time. Compared with the first look alone, 330 arrows were taken back and 169 new ones were found. In
total, 2,752 of the 7,963 pairs got an arrow.

That shows that the extra reading changes the map. It doesn't prove that it makes the map better. For that, I would need a list of correct answers.

### 7.5 Where the vectors are used

Now you have seen all the places where the program compares vectors. There are three, and all of them are in `marauders-map build`:

<figure>
<img src="searches.svg" alt="Three cards. One: length contraction is compared with all 1,384 other ideas. The five closest are Lorentz contraction 0.83, time dilation 0.82, Lorentz-contracted 0.81, length 0.81 and relativity 0.76, and Jev gives them 0.96, 0.01, 0.39, 0.02 and 0.02. Two: black hole is compared with the 75 passages that use the name. Jev reads five from different books, and Crowell 39 gets 0.99. Three: the middle of gravity and black hole is compared with the 20 passages that use both. Jev reads three and gives 0.36.">
<figcaption><strong>Figure 14.</strong> The three searches, each with a real example. The blue numbers are closeness. The orange ones are Jev's answers, and in the third card the answer to <i>do the passages show it?</i></figcaption>
</figure>

1. **The same idea?** (section 5.7) This is the only search that looks at everything. Each idea is compared with every other one.
2. **Where is it explained?** (section 6.1) Here the name comes first. Only passages that use the name are looked at. Closeness, together with the hints from section 6.1, puts them in order.
3. **Which comes first?** (section 7.2) Only passages that use both names are looked at. They are compared with the middle of the two ideas: the two vectors added up, and brought back to length 1.

Why look for the name at all, if there are vectors? Because closeness is about the topic, not the word. Page 298 of Taylor and Wheeler is about white dwarfs and neutron stars. One of its passages has a closeness of 0.58 to *black hole*, about as much as a typical passage that uses the name (0.59). But it never mentions one, so it can't explain it. The word decides which passages are possible, and the vector decides which to read first.

In all three, the vectors only choose what Jev reads. None of their numbers ends up on the map. When you use the app, no vectors are compared. It follows the arrows.

## 8. From arrows to a path

From here on, no AI is involved. The rest is code, and the same arrows always give the same path.

**Circles.** Jev judges one pair at a time, so its answers may not fit together. It said that *rest energy* comes before *system energy*, *system energy* before *mass*, and *mass* before *rest energy*. Then you could never start. To avoid circles, the program puts the arrows in one by one, the
strongest first. An arrow that would close a circle is left out. That happened only 4 times, so 2,748 arrows are left.

**Shortcuts.** If you learn *vector* before *vector field*, and that before *divergence*, an arrow from *vector* to *divergence* adds nothing. The picture leaves out such arrows. That removes 801, and the picture needs 1,947.

<figure>
<img src="circle.svg" alt="Left: Rest energy to System energy 0.87, System energy to Mass 0.90, and Mass to Rest energy 0.86, which is left out. Right: Vector to Vector field 0.97, Vector field to Divergence 0.95, and Vector to Divergence 0.94, which is not drawn.">
<figcaption><strong>Figure 15.</strong> A circle and a shortcut from the real map. In a circle, the weakest arrow goes. A shortcut isn't wrong. The app still lists it with its proof.</figcaption>
</figure>

**The path.** You choose a goal and how many steps to go back. The program collects everything that leads to the goal within these steps. It then puts the ideas in an order in which nothing comes before what it needs. If two ideas don't need each other, the
one that books mention earlier goes first.

<figure>
<img src="path.svg" alt="Thirteen ideas in five columns. Space and Time lead to Spacetime, then Curved spacetime. Acceleration leads to Relative acceleration, and Energy-momentum vector, Momentum components and System energy lead to Mass. Both lead to Spacetime curvature. Curved spacetime and Spacetime curvature lead to Gravity, and Gravity to Black hole. Under each idea is a book and a page.">
<figcaption><strong>Figure 16.</strong> The path to <i>black hole</i>, four steps back. Under each idea is the page that explains it best. The numbers count the pages of the PDF.</figcaption>
</figure>

The 13 pages come from five books. No single book was written in this order. *Curved spacetime* and *spacetime curvature* are both on the path. Many would call that one idea. Jev was undecided, with 0.49, so they stay apart.

## 9. The whole map

### 9.1 How to read it

Figure 17 shows all 1,300 ideas and the 1,947 arrows between them. This is the **knowledge graph** of the nine books. *Graph* is the word mathematicians use for dots joined by lines.

- **A dot is an idea.** Its colour is the kind of book in which it comes up most.
- **An arrow says what comes first.** It starts at the idea you need and ends at the idea that needs it.
- **A large dot is a popular idea.** The more ideas need it, the larger it is. Only the 20 most popular have their names on the map.

*Time* is the most popular: 83 ideas need it directly. Next come *energy* with 81 and *vector* with 71. A third of all arrows start at these 20 ideas. If you are new to the subject, they are a good place to begin.

<!-- web only -->
[Open the map by itself](map.svg) to zoom in.
<!-- end -->

<figure class="page">
<img src="map.svg" alt="The full knowledge graph: 1,300 dots in four colours, joined by 1,947 arrows. Special relativity lies at the upper left with the large dots Time, Energy, Particle and Frame. General relativity is at the lower left with Metric, Coordinate and Tensor. Quantum mechanics is on the right with Operator, Quantum and Hamiltonian. Quantum fields lie in the middle and at the top, around Field. A marks the covariant derivative at the lower left, and B the uncertainty principle on the right.">
<figcaption><strong>Figure 17.</strong> The full knowledge graph. Related ideas stand near each other. An arrow has the colour of the idea where it starts. Figure 18 shows what is around A and B.</figcaption>
</figure>

Nobody told the program that the books belong to four fields. The fields appear by themselves, because each has its own words. 73% of the arrows stay inside one field. The others are bridges. The arrow from *energy* to *first-order energy* leads from special relativity to quantum mechanics.

### 9.2 Two places, seen from close up

Figure 18 zooms in on two ideas. All arrows point to the right, so you can read it like a sentence.

<figure>
<img src="zooms.svg" alt="Two small graphs with all arrows pointing right. A: Derivative leads to Partial derivative, Manifold to Differentiable manifold, Tensor product space and Cotangent space to Tensor. These and the Product rule lead to Covariant derivative. From there arrows lead to Christoffel symbol, Extrinsic curvature tensor, Connection coefficients and Metric compatibility, and on to Killing equations, Curvature tensor and Levi-Civita connection. B: Function and Particle lead to Wave function, Probability to Probability distribution, Function and Operator to Hermitian operator. Wave function and Probability distribution lead to Expectation value. Hermitian operator and Expectation value lead to Uncertainty principle.">
<figcaption><strong>Figure 18.</strong> Two parts of the map. A goes two steps back and two steps ahead, B goes three steps back. The colours are those of figure 17.</figcaption>
</figure>

**A** is the covariant derivative, the derivative for curved spaces. On its left is what you need: partial derivatives, tensors, the product rule, and the kind of space it all happens in. On its right is what you can learn next. From the connection coefficients, one more step takes you to the curvature tensor, which describes how spacetime is curved.

**B** is the uncertainty principle. Two ways lead to it. One is about operators. The other is about probability: a wave function and a probability distribution give an expectation value, the average you'd get from many measurements. Both ways are needed, because the principle says something about the spread of measured values, and operators stand for what is measured.

### 9.3 Why there is always an order

The map is a **directed acyclic graph**, or DAG. The name has two parts:

- **Directed** means that every arrow has a direction. *Function* comes before *wave function*, not the other way round.
- **Acyclic** means that there are no circles. If you follow the arrows, you never come back to where you started. Section 8 made sure of that.

A DAG doesn't have to look like a tree. In a tree, every idea would have only one way leading to it. Here, ways can part and meet again. In B, *function* leads to two ideas, and two ways meet at *expectation value*.

You know other DAGs. The courses of your degree form one, if some courses need others. So do the cells of a spreadsheet, where a formula needs other cells.

DAGs have a useful property: **you can always put them in an order in which nothing comes too early.** Here is why. Suppose every idea needed another one first. Then you could walk back along the arrows forever. But there are only 1,300 ideas, so at some point you'd meet one for the second time. That would be a circle, and there are none. So at least one idea needs nothing. Read it and cross it out. What is left is again a DAG, so again there is an idea that needs nothing now. Go on until everything is crossed out.

This is called **topological sorting**, and Python can do it. Here is B:

```python
from graphlib import TopologicalSorter

needs = {
    "Wave function": ["Function", "Particle"],
    "Probability distribution": ["Probability"],
    "Hermitian operator": ["Function", "Operator"],
    "Expectation value": ["Wave function", "Probability distribution"],
    "Uncertainty principle": ["Hermitian operator", "Expectation value"],
}
print(list(TopologicalSorter(needs).static_order()))
```

It prints *Function*, *Particle*, *Probability*, *Operator*, *Wave function*, *Probability distribution*, *Hermitian operator*, *Expectation value*, *Uncertainty principle*. Other orders are right, too. You could start with *operator*, for example. If you add an arrow from *uncertainty principle* back to *function*, Python stops with a `CycleError`.

On the whole map, 143 ideas have arrows going out but none coming in. These are the places to start, such as *time*, *coordinate* and *operator*. For 542 ideas it is the other way round. They are the ends, and nothing in these books builds on them.

### 9.4 From the map to a path

The whole map is good to look at, but nobody learns 1,300 ideas at once. A path is short. The app starts with 4 steps back, and you can change it:

| Steps back | Half of the paths have at most | Nine in ten have at most | Longest path |
|---|---|---|---|
| 1 | 2 ideas | 4 | 7 |
| 2 | 4 | 8 | 16 |
| 3 | 5 | 13 | 25 |
| **4** | **7** | **18** | **40** |
| All the way | 10 | 45 | 108 |

## 10. What it is made of, and what it costs

<figure>
<img src="parts.svg" alt="On your computer, marauders-map build reads your PDFs and writes one file, marauders-map.db. It sends short passages and questions to Jev at TypeSafe over the internet and gets numbers back. marauders-map open reads the map and the PDFs and shows them in your browser.">
<figcaption><strong>Figure 19.</strong> The parts. Jev is needed only to make the map.</figcaption>
</figure>

Jev is the only AI model. Everything else is ordinary code on your own computer. This section looks at what that code saves, what it forgets, and what it costs.

### 10.1 What the map file contains

The map is one file, `marauders-map.db`, next to your books. It is a **SQLite** database. SQLite is a small database program that needs no server. A whole database is a single file, and you can copy it like a photo.

Inside are six tables:

| Table | One row for | Rows | Size |
|---|---|---|---|
| `books` | each PDF: its file name, title and number of pages | 9 | 0.01&nbsp;MB |
| `passages` | each piece of 200 words: its text, book, section, first and last page | 5,072 | 6.9 MB |
| `ideas` | each idea: its name, other names, how many passages use it, and where books first mention it | 1,300 | 0.1 MB |
| `readings` | an idea and a passage that Jev read for it, with Jev's number. At most five for each idea | 6,432 | 0.1 MB |
| `arrows` | each arrow: from, to, its strength, how often Jev had to look, and the passages that prove it | 2,748 | 0.1 MB |
| `answers` | every answer Jev ever gave, so that nothing is paid for twice | 21,673 | 2.0 MB |

The tables point at each other with numbers. A database of this kind is called **relational**, and the numbers are its **keys**. Figure 20 shows the real rows behind one step of the path to *black hole*.

<figure>
<img src="file.svg" alt="The six tables with one real row each. Ideas: 426 is Black hole. Arrows: from 50, Gravity, to 426, with strength 0.88 after 2 rounds and passages 544, 428 and 1803 as evidence. Readings: idea 426, passage 428, explains 0.99. Passages: 428 is in book 1, pages 39 to 40. Books: 1 is Crowell, Special Relativity, 246 pages. Answers stands alone: a fingerprint, three numbers and 1,407 tokens.">
<figcaption><strong>Figure 20.</strong> What the file says about <i>black hole</i>. Lines join the same number in two tables.</figcaption>
</figure>

Follow the lines. *Black hole* is idea 426. An arrow comes from idea 50, *gravity*, so you should read about gravity first. The best reading for idea 426 is passage 428. That passage starts on page 39 of book 1, and book 1 is Crowell's. This is all the app needs to open the right PDF at the
right page.

You can ask the file yourself, with the program `sqlite3`. Every Mac has it. On Ubuntu, `sudo apt install sqlite3` gets it:

```bash
sqlite3 -readonly books/marauders-map.db
```

Then type a question in SQL, the language of databases. This one asks where to read about black holes. For your own map, put in one of your own ideas. Each `JOIN` is one of the lines in figure 20:

```sql
SELECT books.title, passages.page, readings.explains
FROM readings
JOIN ideas    ON ideas.id    = readings.idea_id
JOIN passages ON passages.id = readings.passage_id
JOIN books    ON books.id    = passages.book_id
WHERE ideas.name = 'Black hole'
ORDER BY readings.explains DESC;
```

These are the same five numbers as in section 6.1:

```text
Crowell Special Relativity|39|0.99
Hayman General Relativity|115|0.18
Taylor Wheeler Spacetime Physics|304|0.08
Kinney General Relativity|158|0.06
Alvarez Gaume Standard Model|128|0.01
```

Three quarters of the file are the text of your books. That is why you shouldn't share it. Your PDFs aren't in it, and neither is your TypeSafe key.

### 10.2 Where are the vectors?

They are not in the file. They live in the computer's memory while `marauders-map build` runs, and are gone when it ends:

| What | Size | Where | For how long |
|---|---|---|---|
| Table of words | 141 MB | memory | about a second |
| 150 recipes | 4 MB | memory | until the build ends |
| Vectors of all passages | 3 MB | memory | until the build ends |
| The map | 9 MB | file | until you delete it |

There are three reasons not to save them. Nothing needs them after the build. Making them takes little more than a second. And they would soon be wrong: a new book changes how rare each word is, so the weights change, then the recipes, and then every vector.

Would a **vector database** help? Such a program saves vectors and builds an index, so that a search can skip most of them. That pays off with millions of vectors. Here, comparing one idea with all 5,072 passages means 760,800 multiplications, and that takes less than a tenth of a millisecond. So
the program simply compares everything it needs, and the result is exact.

### 10.3 Every answer is saved once

The table `answers` has no lines in figure 20. It is the program's memory of what it has already paid for.

Before the program asks Jev something, it makes a **fingerprint** of the request: the name of the model, the state and the questions. A function called SHA-256 turns any text into a short code. The same text always gives the same code, and the smallest change gives a completely different one:

| Request | Fingerprint |
|---|---|
| Is *Wave function* an idea? | `38296007913d237d3222756acae7971e` |
| The same, with a small *w* | `4c54b50af50055f222b22ccedcb19940` |

If the fingerprint is already in the table, the saved answer is used, and it costs nothing. If not, Jev is asked, and the answer goes into the table. The request itself isn't saved, because the program can make it again from your books.

So if the build stops, it goes on where it was. If you add a book, only new questions are paid for. Making my map again from the saved answers, without asking Jev anything, takes 14 seconds. With Jev it takes some minutes: my first build, with 14,619 requests, was done in less than seven.

### 10.4 What it costs

TypeSafe charges for what is sent, counted in **tokens**, and the answers are free. A token is a piece of a word, about four characters of English. This is what each question cost for the nine books, at the price from 1 January 2027, $0.042 per million tokens:

| Question | Requests | Answers | Tokens | Cost |
|---|---|---|---|---|
| Is it an idea? | 1,881 | 1,881 | 883,891 | $0.04 |
| Is it the same idea? | 4,770 | 4,770 | 2,580,671 | $0.11 |
| Does it explain the idea? | 1,751 | 8,508 | 3,700,273 | $0.16 |
| Which comes first? | 11,480 | 34,440 | 17,673,198 | $0.74 |
| **Together** | **19,882** | **49,599** | **24,838,033** | **$1.04** |

The four costs are rounded, so they don't add up exactly.

The program tells you the limit before it starts, and stops when it is reached.

## 11. What it gets wrong

**It mixes levels.** This is the path to the *twin paradox*, a famous puzzle that a first book on relativity explains:

<figure>
<img src="wrong.svg" alt="The path to Twin paradox with fifteen ideas. Most are about frames and rockets. Four are not: ADM action, Hamiltonian constraint, Conjugate momenta and Variation lead to Motion, and they are marked in orange.">
<figcaption><strong>Figure 21.</strong> The four orange ideas don't belong here. You don't need a <i>Hamiltonian constraint</i> to understand <i>motion</i>.</figcaption>
</figure>

What went wrong? The word *motion* has two uses. Taylor and Wheeler write about things that move. Jha's book is about the mathematics of general relativity, and there *motion* mostly comes up in *equations of motion*. You do need a *variation* to
derive those. Jev read Jha's pages and judged them correctly. But the program took one word for one idea, and a first step got four ideas from an advanced book in front of it. With 3 steps instead of 4, the four are gone.

**It misses good words, and keeps odd ones.** *Light* is not on the map. But *fram es* is, which is the word *frames*, broken apart in the text of a PDF.

**It joins too much or too little.** *Density* was joined with *tensor density*, which is a special kind. *Curved spacetime* and *spacetime curvature* were not joined.

**It can name the wrong section.** The best page for *black hole* is right. But the text is from the problems at the end of a chapter. These have no bookmark, so the program names the last section before them.

**Some ideas stand alone.** 116 ideas have no arrow at all.

## 12. What to know before you use it

- **The arrows were not tested.** There are lists of ideas with known answers, and one could measure how often Jev agrees with them. I haven't done that. So I can show you how the map was made and what it looks like, but
  I can't tell you what share of it is right. That is why every arrow comes with the pages behind it.
- **An answer of 0.9 is not a promise.** It says how sure Jev is. Jev can be sure and wrong.
- **The limits are choices, not measurements.** Values such as 0.6 and 0.8 gave sensible results on these books. Others might be better.
- **It was tried on one set of books.** They are about physics and in English. I expect books that explain ideas in words to work best, and books with mostly formulas or code to work badly.
- **Parts of your books leave your computer.** While the map is made, passages go to TypeSafe. Use books that you are allowed to share, and don't publish the map file. It contains their text.
- **Books don't agree, and the map hides that.** One arrow may come from one author's way of teaching. Another author might do it the other way round.

## 13. Try it

You need Python 3.11 or newer, pipx, poppler and a TypeSafe key. The [documentation](https://sutanubhowmick.github.io/pymarauder/) shows every step.

```bash
pipx install pymarauder
marauders-map build books
marauders-map open books
```

Here `books` is a folder with your PDFs. Start with two or three books that you know. Then you can judge the paths yourself.

## About this paper

This paper describes pymarauder 0.1.0. The parts are not new: latent semantic analysis, retrieval, and agents that look again are all well known, and Jev is the work of TypeSafe. My part is how they are put together to find a path through
books, and the choice to let the AI model judge but never write.

Marauders-map is on [GitHub](https://github.com/sutanubhowmick/pymarauder) under the Apache License 2.0. This paper is under the [Creative Commons Attribution 4.0 licence](https://creativecommons.org/licenses/by/4.0/). It is a white paper and has not
been peer reviewed. The program and this paper were written with the help of Claude, an AI model made by Anthropic. The author made the design decisions and is responsible for the content.

Version 1.1 explains the search, the knowledge graph and the map file in more detail. It also corrects one sentence. Version 1.0 said that 150 columns keep most of what matters in the table of words. Measured, it is 28% of the total. The map and all other numbers are the same.

Marauders-map is an independent project. It is not affiliated with or endorsed by TypeSafe, Warner Bros. or J.K. Rowling.

## Appendix A: the questions, word for word

Words in `this type` are labels in the state. Every question is a yes-or-no question for `jev-1.16.0`.

| Is it an idea? | State: `name`, `example` |
|---|---|
| Question | Is `name` the name of an idea that a student of this subject has to learn? |
| Yes | A concept, law, quantity, method or effect that could have its own entry in a textbook's index, such as 'natural selection', 'angular momentum' or 'supply and demand' |
| No | An everyday word, a person, an object in an example, a piece cut out of a longer name, or words that only happen to stand together, such as 'large value' or 'time along' |

| Is it the same idea? | State: `first` and `second`, each with `name` and `example` |
|---|---|
| Question | Do `first` and `second` name the same idea? |
| Yes | Two names for one thing: another spelling, a short and a long form, or the word another book uses for it. A student has to learn it only once |
| No | Related but not the same: one is a part, a kind, an example, a property or a result of the other |

| Does the passage explain it? | State: `idea`, and passages `a` to `e`. The question is asked for each passage |
|---|---|
| Question | Does passage `a` explain what `idea` is? |
| Yes | It defines or introduces the idea, or says in words what it means |
| No | It only uses or mentions the idea, or is mostly formulas or exercises |

| Which comes first? | State: `a`, `b`, and `passages`, each with `book`, `section` and `text` |
|---|---|
| Question 1 | Does a student have to understand `a` before `b` can make sense? |
| Yes | `b` is defined, derived or explained by using `a`, so `a` has to come first |
| No | `b` can be learned without `a`, or `a` itself needs `b`, or the two are only mentioned together |
| Question 2 | Does a student have to understand `b` before `a` can make sense? |
| Yes | `a` is defined, derived or explained by using `b`, so `b` has to come first |
| No | `a` can be learned without `b`, or `b` itself needs `a`, or the two are only mentioned together |
| Question 3 | Do `passages` show how `a` and `b` depend on each other? |
| Yes | At least one passage connects the two ideas in a way that shows which one builds on the other |
| No | The passages mention the ideas without connecting them |

If an idea has other names, they are given with it, as in *Length contraction (also: Lorentz contraction)*.

## Appendix B: the rules and limits

| Step | Rule |
|---|---|
| Passages | 200 words. The next one starts 160 words later |
| Names | At most 5 words, in at least 4 passages |
| Repeated words | 2 or 3 words, at least 8 times in one book |
| Is it an idea? | Yes from 0.6 |
| Table of words | A word must have at least 3 letters and be in at least 3 passages. Value: ln(1 + count) × ln(1 + all passages / passages with the word). Each row gets length 1 |
| Vectors | 150 numbers, from 170 random recipes and 4 rounds |
| Pairs for "same idea" | The 5 nearest ideas, with a closeness of at least 0.6 |
| Same idea | Yes from 0.8. No idea joins a group if Jev gave less than 0.5 for it and one of the group |
| Number of ideas | At most 1,500, those the books say most about |
| Explanation | 5 passages for each look, at most 3 looks. Good from 0.6 |
| Pairs for "which first" | At least 3 shared passages. The 5 ideas most tied to it, and 4 more common ones. Also names inside names |
| Which first | 3 passages for each look, at most 3 looks |
| Look again | If the stronger direction has at least 0.35, and it is below 0.7, or less than 0.2 ahead, or the last passages showed too little (below 0.5) |
| Arrow | At least 0.6, and at least 0.15 ahead. Looks count by how much their passages showed, but at least 0.05 |

## Appendix C: the nine books

Their authors let everyone share them. Thank you. The figures call them by the names in bold.

| Book | Pages | Licence |
|---|---|---|
| **Álvarez-Gaumé**: L. Álvarez-Gaumé and M. Á. Vázquez-Mozo, *Lectures on Field Theory and the Standard Model: A Symmetry-Oriented Approach* (2023). [arXiv:2306.08097](https://arxiv.org/abs/2306.08097) | 136 | CC BY 4.0 |
| **Crowell**: B. Crowell, *Special Relativity* (2013, revised 2020). [lightandmatter.com](https://www.lightandmatter.com) | 246 | CC BY-SA |
| **Date**: G. Date, *Lectures on Introduction to Quantum Field Theory* (2022). [arXiv:2207.02243](https://arxiv.org/abs/2207.02243) | 249 | CC BY 4.0 |
| **Hayman**: P. Hayman, *A Lean and Mean Introduction to Modern General Relativity* (2024). [arXiv:2412.08026](https://arxiv.org/abs/2412.08026) | 158 | CC BY 4.0 |
| **Idema**: T. Idema, *Introduction to Quantum Mechanics*, edition 1.4 (2026). [TU Delft OPEN](https://books.open.tudelft.nl/home/catalog/book/206) | 212 | CC BY 4.0 |
| **Jha**: R. Jha, *Introduction to Hamiltonian Formulation of General Relativity and Homogeneous Cosmologies* (2022, second version 2023). [arXiv:2204.03537](https://arxiv.org/abs/2204.03537) | 108 | CC BY 4.0 |
| **Kinney**: W. H. Kinney, *Twenty-Three Lectures on General Relativity* (2026). [arXiv:2612.06502](https://arxiv.org/abs/2612.06502) | 189 | CC BY-SA 4.0 |
| **Levy**: J. Levy, *From Qubit to Qubit: A Graduate Course in Quantum Mechanics* (2026). [arXiv:2605.01585](https://arxiv.org/abs/2605.01585) | 354 | CC BY 4.0 |
| **Taylor & Wheeler**: E. F. Taylor and J. A. Wheeler, *Spacetime Physics*, second edition | 324 | CC BY 4.0 since 2019 |

## Appendix D: how the numbers were made

The map was made on 25 December 2026, with `jev-1.16.0`. I built it twice. The first map had at most 800 ideas. For the second, the limit was raised to 1,400, and all 1,300 ideas fit. All numbers in this paper are about the second map. Both builds together sent 27.6 million tokens, $1.16 at the price
in section 10.4. The table there counts only the requests that the second map needs, which is what you would pay for the same books.

The figures and numbers come from a script, `scripts/paper_figures.py`, in the [repository](https://github.com/sutanubhowmick/pymarauder). It goes through the whole build once more with the saved answers, and never contacts Jev. It needs the map file, which isn't published because it contains the text of the books.

| Section | What was done |
|---|---|
| 2.3 | 49,599 answers × 10 seconds = 137.8 hours |
| 5.3 | 1,385 × 1,384 / 2 = 958,420 pairs |
| 5.4, 5.5 | The total is the sum of all squared values in the table. The best possible 28.5% comes from an exact calculation. The times are for one laptop, an Apple M1: the exact SVD once, the quick way five times |
| 5.6 | "With all 6,944 words" means the same average and the same formula, with the rows of the table in place of the vectors. The 88 pairs are those with 0.8 or more from Jev. The vectors had suggested them in the first place, so this shows how the vectors work and is not a test of them. 150 is my choice. I haven't compared it with other sizes |
| 7.1 | 1,300 × 1,299 / 2 = 844,350 pairs, with 1,566 tokens each, the average of the first look |
| 7.4 | The rule for an arrow, applied once to the first look alone and once to all looks |
| 7.5 | One comparison for each idea and each passage that uses it, and one for each pair and each passage that uses both |
| 9.1, 9.3 | The size of a dot, the popular ideas and the counts use all 2,748 arrows. Figures 17 and 18 leave out the shortcuts, so 1,947 arrows are drawn |
| 9.4 | One path for each of the 1,300 ideas |
| 10.1 | Sizes from SQLite's own table `dbstat`, for my file. It has more answers than the 19,882 requests of the second map, because those of the first map are still in it |
| 10.3 | An Apple M1 with 8 GB of memory. "Less than seven minutes" is the time from the creation of the map file to the finished output |
| 11 | "Motion" in the passages of Jha's book: 78 times, 56 of them in "equation of motion" or "equations of motion". In Taylor and Wheeler: 335 times, never in these words |
| Figure 17 | The 150 numbers of each idea were turned into 2 with t-SNE, a method that keeps close things close. Half of the pull comes from the arrows. The dots were then spread over the page, and those that touched were moved apart. Distances between far dots mean little |

The prices were read on [TypeSafe's page](https://docs.typesafe.ai/models) on 26 December 2026.

## References

1. C. Liang, Z. Wu, W. Huang and C. L. Giles. Measuring Prerequisite Relations Among Concepts. *EMNLP* (2015), 1668–1674.
   [doi.org/10.18653/v1/D15-1193](https://doi.org/10.18653/v1/D15-1193)
2. L. Pan, C. Li, J. Li and J. Tang. Prerequisite Relation Learning for Concepts in MOOCs. *ACL* (2017), 1447–1456.
   [doi.org/10.18653/v1/P17-1133](https://doi.org/10.18653/v1/P17-1133)
3. D. Kahneman. *Thinking, Fast and Slow*. Farrar, Straus and Giroux (2011).
4. TypeSafe. System One. [docs.typesafe.ai/concepts/system-one](https://docs.typesafe.ai/concepts/system-one)
5. TypeSafe. Model jaggedness. [docs.typesafe.ai/model-jaggedness](https://docs.typesafe.ai/model-jaggedness)
6. S. Deerwester, S. T. Dumais, G. W. Furnas, T. K. Landauer and R. Harshman. Indexing by Latent Semantic Analysis. *Journal
   of the American Society for Information Science* 41(6), 391–407 (1990).
7. N. Halko, P. G. Martinsson and J. A. Tropp. Finding Structure with Randomness: Probabilistic Algorithms for Constructing
   Approximate Matrix Decompositions. *SIAM Review* 53(2), 217–288 (2011). [arXiv:0909.4061](https://arxiv.org/abs/0909.4061)
8. P. Lewis et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (2020).
   [arXiv:2005.11401](https://arxiv.org/abs/2005.11401)
9. S. Yao et al. ReAct: Synergizing Reasoning and Acting in Language Models (2022).
   [arXiv:2210.03629](https://arxiv.org/abs/2210.03629)

<!-- web only -->
## How to cite

> S. Bhowmick. *Marauders-map: a path through your books to what you want to learn*. White paper, version 1.1, December
> 2026. [sutanubhowmick.github.io/pymarauder/paper](https://sutanubhowmick.github.io/pymarauder/paper/)
<!-- end -->
