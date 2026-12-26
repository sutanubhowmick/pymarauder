"""Everything Marauders-map asks Jev. Jev answers each question with a number from 0 to 1.

Jev cannot write, so the map never contains text from an AI: only the books' own words.
"""

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor

from pymarauder import MapError

MODEL = "jev-1.16.0"  # always one exact version, so the same question gets the same kind of answer
PRICE = 0.042 / 1_000_000  # dollars per input token from 1 January 2027; answers are free
AT_ONCE = 8  # requests at the same time
BLOCK = 64  # answers are saved after this many

# Each question: what is asked, when the answer is yes, when it is no.
IS_IDEA = {
    "idea": (
        "Is `name` the name of an idea that a student of this subject has to learn?",
        "A concept, law, quantity, method or effect that could have its own entry in a textbook's "
        "index, such as 'natural selection', 'angular momentum' or 'supply and demand'",
        "An everyday word, a person, an object in an example, a piece cut out of a longer name, "
        "or words that only happen to stand together, such as 'large value' or 'time along'",
    )
}
IS_SAME = {
    "same": (
        "Do `first` and `second` name the same idea?",
        "Two names for one thing: another spelling, a short and a long form, or the word another "
        "book uses for it. A student has to learn it only once",
        "Related but not the same: one is a part, a kind, an example, a property or a result of "
        "the other",
    )
}
WHICH_FIRST = {
    "a_first": (
        "Does a student have to understand `a` before `b` can make sense?",
        "`b` is defined, derived or explained by using `a`, so `a` has to come first",
        "`b` can be learned without `a`, or `a` itself needs `b`, or the two are only mentioned "
        "together",
    ),
    "b_first": (
        "Does a student have to understand `b` before `a` can make sense?",
        "`a` is defined, derived or explained by using `b`, so `b` has to come first",
        "`a` can be learned without `b`, or `b` itself needs `a`, or the two are only mentioned "
        "together",
    ),
    "enough": (
        "Do `passages` show how `a` and `b` depend on each other?",
        "At least one passage connects the two ideas in a way that shows which one builds on the "
        "other",
        "The passages mention the ideas without connecting them",
    ),
}


def explains(letters):
    """One question for each passage: does it explain the idea?"""
    return {
        letter: (
            f"Does passage `{letter}` explain what `idea` is?",
            "It defines or introduces the idea, or says in words what it means",
            "It only uses or mentions the idea, or is mostly formulas or exercises",
        )
        for letter in letters
    }


class Jev:
    """Asks many questions at once, saves every answer, and stops at a spending limit."""

    def __init__(self, client, db, limit):
        self.client, self.db, self.limit = client, db, limit
        self.tokens = self.asked = self.reused = 0

    @property
    def spent(self):
        return self.tokens * PRICE

    def ask(self, jobs, progress=lambda done, total: None):
        """`jobs` is a list of (what Jev reads, questions). Returns the answers in that order."""
        prints = [fingerprint(*job) for job in jobs]
        answers = {}
        for mark in set(prints):
            row = self.db.execute("SELECT answer FROM answers WHERE question = ?", (mark,))
            if saved := row.fetchone():
                answers[mark] = json.loads(saved["answer"])
        self.reused += len(answers)
        new = {mark: job for mark, job in zip(prints, jobs, strict=True) if mark not in answers}
        todo = list(new.items())
        total = len(answers) + len(todo)
        progress(len(answers), total)
        with ThreadPoolExecutor(AT_ONCE) as pool:
            for start in range(0, len(todo), BLOCK):
                block = todo[start : start + BLOCK]
                if self.spent >= self.limit:
                    raise MapError(
                        f"Stopped at your limit of ${self.limit:.2f}. All answers are saved. "
                        "To go on from here, run the same command with a higher --limit."
                    )
                waiting = [(mark, pool.submit(self.send, *job)) for mark, job in block]
                problem = None
                with self.db:
                    for mark, reply in waiting:
                        try:
                            answer, tokens = reply.result()
                        except Exception as error:  # keep the others: they are paid for
                            problem = problem or error
                            continue
                        answers[mark] = answer
                        self.tokens += tokens
                        self.asked += 1
                        self.db.execute(
                            "INSERT OR REPLACE INTO answers VALUES (?, ?, ?)",
                            (mark, json.dumps(answer), tokens),
                        )
                if problem:
                    raise explain(problem) from problem
                progress(len(answers), total)
        return [answers[mark] for mark in prints]

    def send(self, material, questions):
        from typesafe_sdk import Noul

        asked = {
            name: Noul(instructions=text, criteria={"true": yes, "false": no})
            for name, (text, yes, no) in questions.items()
        }
        result = self.client.system_one(material, asked, model=MODEL)
        answer = {name: round(float(result.answers[name].noul), 4) for name in questions}
        return answer, result.usage.input_tokens or 0


def fingerprint(material, questions):
    everything = json.dumps([MODEL, material, questions], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(everything.encode()).hexdigest()[:32]


def explain(error):
    from typesafe_sdk import TypeSafeAuthenticationError, TypeSafeError

    if isinstance(error, TypeSafeAuthenticationError):
        return MapError("TypeSafe did not accept your key. Check TYPESAFE_API_KEY.")
    if isinstance(error, TypeSafeError):
        return MapError(
            f"Jev stopped answering ({type(error).__name__}: {str(error)[:200]}).\n"
            "All answers so far are saved. Run the same command again to go on from here."
        )
    return error


def connect(env_file=".env"):
    """A client with your key, from the environment or from a .env file."""
    from dotenv import dotenv_values
    from typesafe_sdk import TypeSafeClient

    key = os.environ.get("TYPESAFE_API_KEY") or dotenv_values(env_file).get("TYPESAFE_API_KEY")
    if not key:
        raise MapError(
            "Your TypeSafe key was not found. Put a line TYPESAFE_API_KEY=... into a file named "
            ".env in the folder you are in."
        )
    return TypeSafeClient(api_key=key)
