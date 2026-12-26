"""A stand-in for Jev, so tests never use the network or cost money.

It is no judge at all: it follows simple rules, only so that every part of the program has
answers to work with.
"""

import threading
from types import SimpleNamespace

NOT_IDEAS = {"defined", "type", "property", "time does"}


class FakeJev:
    def __init__(self, order=(), same=(), unsure=()):
        self.order = [name.lower() for name in order]  # earlier names come first
        self.same = [{a.lower(), b.lower()} for a, b in same]
        self.unsure = [{a.lower(), b.lower()} for a, b in unsure]
        self.calls = []
        self.lock = threading.Lock()

    def system_one(self, state, questions, model=None):
        with self.lock:
            self.calls.append(state)
        answers = {name: SimpleNamespace(noul=self.answer(name, state)) for name in questions}
        tokens = len(str(state)) // 4 + 100 * len(questions)
        return SimpleNamespace(answers=answers, usage=SimpleNamespace(input_tokens=tokens))

    def rank(self, name):
        name = name.split(" (also")[0].lower()
        return self.order.index(name) if name in self.order else None

    def answer(self, question, state):
        if question == "idea":
            return 0.1 if state["name"].lower() in NOT_IDEAS else 0.9
        if question == "same":
            names = {state["first"]["name"].lower(), state["second"]["name"].lower()}
            return 0.95 if names in self.same else 0.05
        if question in ("a_first", "b_first", "enough"):
            names = {state[side].split(" (also")[0].lower() for side in "ab"}
            if names in self.unsure:
                return {"a_first": 0.5, "b_first": 0.5, "enough": 0.2}[question]
            a, b = self.rank(state["a"]), self.rank(state["b"])
            if question == "enough":
                return 0.9
            if a is None or b is None:
                return 0.1
            return 0.9 if (a < b) == (question == "a_first") else 0.1
        return 0.8 if " is " in state[question] else 0.3  # does this passage explain it?
