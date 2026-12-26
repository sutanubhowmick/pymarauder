"""Find passages by meaning, with vectors made from the books themselves.

Words that appear in the same kind of passage get similar vectors (latent semantic analysis).
So a word that only one book uses, such as "momenergy", still lands near what it stands for.
Nothing is downloaded, and a few thousand passages need no vector database.
"""

import numpy as np

from pymarauder.ideas import SMALL, words_of

SIZE = 150  # numbers in a vector
FEWEST = 3  # a word must be in this many passages to say something


def unit(rows):
    return rows / np.maximum(np.linalg.norm(rows, axis=-1, keepdims=True), 1e-9)


class Search:
    def __init__(self, texts):
        """`texts` is {passage number: text}."""
        self.numbers = list(texts)
        self.row = {number: row for row, number in enumerate(self.numbers)}
        bags = [[w for w in words_of(t) if len(w) > 2 and w not in SMALL] for t in texts.values()]
        seen = {}
        for bag in bags:
            for word in set(bag):
                seen[word] = seen.get(word, 0) + 1
        self.columns = {
            w: i for i, w in enumerate(sorted(w for w, n in seen.items() if n >= FEWEST))
        }
        table = np.zeros((len(bags), len(self.columns)), dtype=np.float32)
        for row, bag in enumerate(bags):
            for word in bag:
                if word in self.columns:
                    table[row, self.columns[word]] += 1
        self.weights = np.array(
            [np.log(1 + len(bags) / seen[word]) for word in self.columns], dtype=np.float32
        )
        table = unit(np.log1p(table) * self.weights)
        self.directions = main_directions(table, min(SIZE, *table.shape))
        self.vectors = unit(table @ self.directions)

    def vector(self, text):
        row = np.zeros(len(self.columns), dtype=np.float32)
        for word in words_of(text):
            if word in self.columns:
                row[self.columns[word]] = self.weights[self.columns[word]]
        return unit(row @ self.directions)

    def vector_of(self, idea):
        """An idea means what the passages about it say."""
        rows = [self.row[number] for number in idea.places]
        how_often = np.log1p(np.array(list(idea.places.values()), dtype=np.float32))
        return unit(how_often @ self.vectors[rows])

    def closest(self, vector, count=10):
        """The passages nearest to a vector: [(passage number, closeness)]."""
        scores = self.vectors @ vector
        return [(self.numbers[row], float(scores[row])) for row in np.argsort(-scores)[:count]]


def main_directions(table, size, seed=0):
    """The directions in which the passages differ most (a randomised SVD: quick and repeatable)."""
    rng = np.random.default_rng(seed)
    basis = rng.standard_normal((table.shape[1], min(size + 20, *table.shape)), dtype=np.float32)
    for _ in range(4):
        basis, _ = np.linalg.qr(table.T @ (table @ basis))
    _, _, directions = np.linalg.svd(table @ basis, full_matrices=False)
    return (basis @ directions.T)[:, :size]
