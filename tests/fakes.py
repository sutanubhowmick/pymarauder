"""Stand-ins, so tests never use the network, cost money or need real books.

FakeJev is no judge at all: it follows simple rules, only so that every part of the program has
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


def write_pdf(path, text=""):
    """A real PDF with one page. Without text it is like a scan: a page, but no words."""
    lines = [text[i : i + 80] for i in range(0, len(text), 80)]
    page = "BT /F1 10 Tf 12 TL 40 750 Td " + " ".join(f"({line}) Tj T*" for line in lines) + " ET"
    parts = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(page)} >>\nstream\n{page}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    data, starts = "%PDF-1.4\n", []
    for number, part in enumerate(parts, 1):
        starts.append(len(data))
        data += f"{number} 0 obj\n{part}\nendobj\n"
    table = "".join(f"{start:010} 00000 n \n" for start in starts)
    data += (
        f"xref\n0 {len(parts) + 1}\n0000000000 65535 f \n{table}"
        f"trailer\n<< /Size {len(parts) + 1} /Root 1 0 R >>\nstartxref\n{len(data)}\n%%EOF\n"
    )
    path.write_bytes(data.encode("ascii"))
