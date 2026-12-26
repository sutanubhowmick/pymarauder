"""The real SDK against a pretend server: what is sent, and what happens when it says no."""

import json

import httpx2
import pytest
from typesafe_sdk import RetryPolicy, TypeSafeClient

from pymarauder import MapError
from pymarauder.jev import MODEL, WHICH_FIRST, Jev
from pymarauder.store import open_map

MATERIAL = {"a": "Metric", "b": "Curvature", "passages": [{"book": "A book", "text": "..."}]}


def client(answer):
    return TypeSafeClient(
        api_key="not-a-real-key",
        transport=httpx2.MockTransport(answer),
        retry=RetryPolicy(max_retries=0),
        compression=False,
    )


def test_what_is_sent_and_what_comes_back(tmp_path):
    seen = []

    def answer(request):
        seen.append(json.loads(request.content))
        values = {"a_first": 0.91, "b_first": 0.04, "enough": 0.8}
        return httpx2.Response(
            200,
            json={
                "model": MODEL,
                "answers": {name: {"type": "noul", "noul": x} for name, x in values.items()},
                "usage": {"input_tokens": 1000},
            },
        )

    jev = Jev(client(answer), open_map(tmp_path, create=True), limit=1)
    assert (
        jev.ask([(MATERIAL, WHICH_FIRST)] * 2)
        == [{"a_first": 0.91, "b_first": 0.04, "enough": 0.8}] * 2
    )
    assert len(seen) == 1  # the same question is sent once
    assert seen[0]["model"] == MODEL
    assert seen[0]["state"] == MATERIAL
    assert set(seen[0]["questions"]) == {"a_first", "b_first", "enough"}
    assert set(seen[0]["questions"]["a_first"]["criteria"]) == {"true", "false"}
    assert jev.spent == pytest.approx(0.000042)


def test_a_rejected_key_is_explained_without_showing_it(tmp_path):
    def answer(request):
        return httpx2.Response(401, json={"error": {"message": "bad key"}})

    jev = Jev(client(answer), open_map(tmp_path, create=True), limit=1)
    with pytest.raises(MapError, match="did not accept your key") as error:
        jev.ask([(MATERIAL, WHICH_FIRST)])
    assert "not-a-real-key" not in str(error.value)
