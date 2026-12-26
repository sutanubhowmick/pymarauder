"""Ask Jev one of the questions that Marauders-map asks: is this name an idea?

    python ask_jev.py

It needs your TypeSafe key in a file named .env in the same folder. It sends two small requests,
which cost far less than a cent. Both examples are from T. Idema, Introduction to Quantum Mechanics
(CC BY 4.0).
"""

from dotenv import dotenv_values
from typesafe_sdk import Noul, TypeSafeClient

states = [
    {
        "name": "Wave function",
        "example": "this wave function gives us the probability of finding the particle at a "
        "certain place at a given time. 1.3.1 WAVE FUNCTION AND PARTICLE PROBABILITY DENSITY",
    },
    {
        "name": "Higher",
        "example": "exist in a discrete set of stable orbits with radii given by equation (1.5) "
        "and associated energies given by (1.6). ‘Higher' orbits with larger radii carry more "
        "energy. An electron in the lowest possible orbit will thus be globally stable. If this "
        "were classical physics,",
    },
]
question = Noul(
    instructions="Is `name` the name of an idea that a student of this subject has to learn?",
    criteria={
        "true": "A concept, law, quantity, method or effect that could have its own entry in a "
        "textbook's index, such as 'natural selection', 'angular momentum' or 'supply and demand'",
        "false": "An everyday word, a person, an object in an example, a piece cut out of a "
        "longer name, or words that only happen to stand together, such as 'large value' or "
        "'time along'",
    },
)
with TypeSafeClient(api_key=dotenv_values(".env")["TYPESAFE_API_KEY"]) as jev:
    for state in states:
        result = jev.system_one(state, {"idea": question}, model="jev-1.16.0")
        print(f"{state['name']}: {result.answers['idea'].noul:.2f}")
