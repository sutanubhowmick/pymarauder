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
White paper, version 1.0, December 2026. Describes pymarauder 0.1.0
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
<figcaption><strong>Figure 1.</strong> What goes in and what comes out. The path is real, but shortened. Figure 9 shows all of it. Appendix C has the full titles of the books.</figcaption>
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

Comparing every idea with every other would be 958,420 pairs, far too many. So a simple search first finds names that are used in the same kind of passage. It works in three steps.

**Step 1: count words.** For each passage, the program counts how often each word comes up. Common words say little about a passage, so rare words count more:

<p class="eq"><math display="block"><mi mathvariant="normal">weight of a word</mi><mo>=</mo><mi>ln</mi><mo>(</mo><mn>1</mn><mo>+</mo><mfrac><mtext>all passages</mtext><mtext>passages with this word</mtext></mfrac><mo>)</mo></math></p>

*Energy* is in 1,222 of the 5,072 passages. Its weight is ln(1 + 5,072 / 1,222) = 1.64. *Entangled* is in only 50. Its weight is ln(1 + 5,072 / 50) = 4.63, almost three times as much.

**Step 2: make it shorter.** That gives a table with 5,072 rows, one for each passage, and 6,944 columns, one for each word. Many columns say nearly the same: where *qubit* is, *gate* is often close. A
method from 1990, **latent semantic analysis** [6], squeezes the table into 150 columns and keeps most of what matters. The program uses a quick way to do that [7]. Now each passage is a list of
150 numbers, a **vector**. The vector of an idea is an average of the passages it is in. Passages that use it often count more.

**Step 3: compare.** Two vectors are compared by multiplying them, number by number, and adding everything up:

<p class="eq"><math display="block"><mi mathvariant="normal">closeness</mi><mo>=</mo><msub><mi>a</mi><mn>1</mn></msub><msub><mi>b</mi><mn>1</mn></msub><mo>+</mo><msub><mi>a</mi><mn>2</mn></msub><msub><mi>b</mi><mn>2</mn></msub><mo>+</mo><mo>…</mo><mo>+</mo><msub><mi>a</mi><mn>150</mn></msub><msub><mi>b</mi><mn>150</mn></msub></math></p>

All vectors have length 1, so the result is at most 1. The closer to 1, the more alike the passages are:

| Two ideas | Closeness |
|---|---|
| Momentum-energy and Momenergy | 0.94 |
| Length contraction and Lorentz contraction | 0.83 |
| Length contraction and Qubit | 0.14 |

*Momenergy* is a word that only Taylor and Wheeler use, for momentum and energy together. The search has no dictionary. It learned from the books alone that the two belong together.

### 5.4 The same idea, or only related?

Close doesn't mean the same. *Length contraction* and *time dilation* are close too, but they are two ideas. So the search only suggests, and Jev decides. It gets both names with an example each, and one
question: *do they name the same idea?*

| Two names | Jev |
|---|---|
| Momentum-energy, Momenergy | 0.99 |
| Length contraction, Lorentz contraction | 0.96 |
| Christoffel symbol, Connection coefficients | 0.66 |
| Interval, Proper distance | 0.26 |

Joining two different ideas does more harm than listing one idea twice, so the limit is higher here: 0.8. *Christoffel symbol* and *connection coefficients* stay apart. A physicist could argue either
way.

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
<figcaption><strong>Figure 5.</strong> For how many of the 1,300 ideas Jev found a passage that explains them, with an answer of 0.6 or more.</figcaption>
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
<figcaption><strong>Figure 6.</strong> The loop. Jev judges, and fixed rules decide what happens next.</figcaption>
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
<figcaption><strong>Figure 7.</strong> Jev's real answers. After the second look, both the direction and the proof are clear.</figcaption>
</figure>

Now there are two sets of answers. The program takes an average, in which a look counts more if its passages showed more:

<p class="eq"><math display="block"><mfrac><mrow><mn>0.36</mn><mo>×</mo><mn>0.73</mn><mo>+</mo><mn>0.98</mn><mo>×</mo><mn>0.93</mn></mrow><mrow><mn>0.36</mn><mo>+</mo><mn>0.98</mn></mrow></mfrac><mo>=</mo><mn>0.88</mn></math></p>

In the same way, *black hole* first gets 0.01. An arrow needs at least 0.6, and must win by at least 0.15. This one does. The map gets an arrow from *gravity* to *black hole* with a strength of 0.88, and remembers the three
passages of the second look as its proof.

### 7.4 Does looking again change anything?

It does. For 2,009 pairs, one look wasn't enough. For 1,508 of these, the program looked a third time. Compared with the first look alone, 330 arrows were taken back and 169 new ones were found. In
total, 2,752 of the 7,963 pairs got an arrow.

That shows that the extra reading changes the map. It doesn't prove that it makes the map better. For that, I would need a list of correct answers.

## 8. From arrows to a path

From here on, no AI is involved. The rest is code, and the same arrows always give the same path.

**Circles.** Jev judges one pair at a time, so its answers may not fit together. It said that *rest energy* comes before *system energy*, *system energy* before *mass*, and *mass* before *rest energy*. Then you could never start. To avoid circles, the program puts the arrows in one by one, the
strongest first. An arrow that would close a circle is left out. That happened only 4 times, so 2,748 arrows are left.

**Shortcuts.** If you learn *vector* before *vector field*, and that before *divergence*, an arrow from *vector* to *divergence* adds nothing. The picture leaves out such arrows. That removes 801, and the picture needs 1,947.

<figure>
<img src="circle.svg" alt="Left: Rest energy to System energy 0.87, System energy to Mass 0.90, and Mass to Rest energy 0.86, which is left out. Right: Vector to Vector field 0.97, Vector field to Divergence 0.95, and Vector to Divergence 0.94, which is not drawn.">
<figcaption><strong>Figure 8.</strong> A circle and a shortcut from the real map. In a circle, the weakest arrow goes. A shortcut isn't wrong. The app still lists it with its proof.</figcaption>
</figure>

**The path.** You choose a goal and how many steps to go back. The program collects everything that leads to the goal within these steps. It then puts the ideas in an order in which nothing comes before what it needs. If two ideas don't need each other, the
one that books mention earlier goes first.

<figure>
<img src="path.svg" alt="Thirteen ideas in five columns. Space and Time lead to Spacetime, then Curved spacetime. Acceleration leads to Relative acceleration, and Energy-momentum vector, Momentum components and System energy lead to Mass. Both lead to Spacetime curvature. Curved spacetime and Spacetime curvature lead to Gravity, and Gravity to Black hole. Under each idea is a book and a page.">
<figcaption><strong>Figure 9.</strong> The path to <i>black hole</i>, four steps back. Under each idea is the page that explains it best. The numbers count the pages of the PDF.</figcaption>
</figure>

The 13 pages come from five books. No single book was written in this order. *Curved spacetime* and *spacetime curvature* are both on the path. Many would call that one idea. Jev was undecided, with 0.49, so they stay apart.

## 9. The whole map

Figure 10 shows all ideas at once. Nobody told the search that these books belong to four fields. The fields appear by themselves, because each has its own words. They also overlap: 893 of the 1,300 ideas come up in more than one book.

The whole map is good to look at and useless to learn from. A path is useful, if it isn't too long:

| Steps back | Half of the paths have at most | Nine in ten have at most | Longest path |
|---|---|---|---|
| 1 | 2 ideas | 4 | 7 |
| 2 | 4 | 8 | 16 |
| 3 | 5 | 13 | 25 |
| **4** | **7** | **18** | **40** |
| All the way | 10 | 45 | 108 |

The app starts with 4 steps, and you can change it.

<figure>
<img src="map.svg" alt="1,300 dots joined by thin lines. Ideas from special relativity lie at the upper left, general relativity at the lower left, quantum mechanics at the right and quantum fields in the upper middle. The path to Black hole is drawn in orange.">
<figcaption><strong>Figure 10.</strong> All ideas. Two dots are close if the books talk about them in similar passages. The small maps show in which kind of book each idea comes up most. The path from figure 9 is orange.</figcaption>
</figure>

## 10. What it is made of, and what it costs

<figure>
<img src="parts.svg" alt="On your computer, marauders-map build reads your PDFs and writes one file, marauders-map.db. It sends short passages and questions to Jev at TypeSafe over the internet and gets numbers back. marauders-map open reads the map and the PDFs and shows them in your browser.">
<figcaption><strong>Figure 11.</strong> The parts. Jev is needed only to make the map.</figcaption>
</figure>

There is no vector database and no second AI model. For a few thousand passages, comparing vectors one by one takes no time that you would notice. Everything, with the text of the books, is in one SQLite file next to them.

Every answer from Jev is saved in that file as well, under a fingerprint of the exact question. If the build stops, it goes on where it was. Making the map again from the saved answers, without asking Jev anything, takes 14 seconds. With Jev it takes some minutes: my first build, with 14,619 requests, was done in less than seven.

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
<figcaption><strong>Figure 12.</strong> The four orange ideas don't belong here. You don't need a <i>Hamiltonian constraint</i> to understand <i>motion</i>.</figcaption>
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
| Search | 150 numbers for each passage. A word must be in at least 3 passages |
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
in section 10. The table there counts only the requests that the second map needs, which is what you would pay for the same books.

The figures and numbers come from a script, `scripts/paper_figures.py`, in the [repository](https://github.com/sutanubhowmick/pymarauder). It goes through the whole build once more with the saved answers, and never contacts Jev. It needs the map file, which isn't published because it contains the text of the books.

| Section | What was done |
|---|---|
| 2.3 | 49,599 answers × 10 seconds = 137.8 hours |
| 5.3 | 1,385 × 1,384 / 2 = 958,420 pairs |
| 7.1 | 1,300 × 1,299 / 2 = 844,350 pairs, with 1,566 tokens each, the average of the first look |
| 7.4 | The rule for an arrow, applied once to the first look alone and once to all looks |
| 9 | One path for each of the 1,300 ideas |
| 10 | An Apple M1 with 8 GB of memory. "Less than seven minutes" is the time from the creation of the map file to the finished output |
| 11 | "Motion" in the passages of Jha's book: 78 times, 56 of them in "equation of motion" or "equations of motion". In Taylor and Wheeler: 335 times, never in these words |
| Figure 10 | The 150 numbers of each idea were turned into 2 with t-SNE, a method that keeps close things close. Distances between far dots mean little |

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

> S. Bhowmick. *Marauders-map: a path through your books to what you want to learn*. White paper, version 1.0, December
> 2026. [sutanubhowmick.github.io/pymarauder/paper](https://sutanubhowmick.github.io/pymarauder/paper/)
<!-- end -->
