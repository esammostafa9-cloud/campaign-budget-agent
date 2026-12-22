"""Creatives are described once, in batches, from small frames, and never from outside the dataset."""

import base64
import json

import cv2
import numpy as np
import pytest
from conftest import DATASET, FakeClient, completion, make_evidence

from campaign_agent.creatives.inspector import MAX_FRAMES, CreativeInspector, frame_times, resolve
from campaign_agent.data.tools import Tools
from campaign_agent.planning.rendering import decision_view

NOTE = {
    "summary": "A red mug on a desk.",
    "product_shown": "mug",
    "product_first_visible_ms": 0,
    "offer_or_cta_text": "Order now",
    "on_screen_language": "English",
    "frames": [{"t_ms": 0, "shown": "red mug", "on_screen_text": "Order now"}],
}


def notes(*summaries):
    entries = [{"creative_id": f"C{n}", **NOTE, "summary": s} for n, s in enumerate(summaries, 1)]
    return completion(json.dumps({"creatives": entries}))


@pytest.fixture
def dataset(tmp_path, monkeypatch):
    monkeypatch.setenv("CAMPAIGN_DATASET_DIR", str(tmp_path / "dataset"))
    monkeypatch.setenv("CAMPAIGN_STATE_DIR", str(tmp_path / "state"))
    (tmp_path / "dataset" / "media").mkdir(parents=True)

    def add(name, height=64, width=64):
        image = np.full((height, width, 3), 20 * (ord(name[0]) - 96) % 255, np.uint8)
        path = f"media/{name}.png"
        cv2.imwrite(str(tmp_path / "dataset" / path), image)
        return path

    return add


def quiet(llm):
    return CreativeInspector(llm, log=lambda message: None)


def test_a_file_is_described_once_and_sent_small(dataset, make_llm):
    path = dataset("poster", 1600, 1200)
    client = FakeClient(notes("poster"))
    inspector = quiet(make_llm(gemini=client))
    assert inspector.describe([path]) == inspector.describe([path])
    assert len(client.requests) == 1
    url = next(p for p in client.requests[0]["messages"][0]["content"] if p["type"] == "image_url")["image_url"]["url"]
    image = cv2.imdecode(np.frombuffer(base64.b64decode(url.split(",")[1]), np.uint8), cv2.IMREAD_COLOR)
    assert max(image.shape[:2]) == 512


def test_files_share_a_call_but_have_separate_notes(dataset, make_llm):
    paths = [dataset(name) for name in ("a", "b", "c")]
    client = FakeClient(notes("first", "second"), notes("third"))
    described = quiet(make_llm(gemini=client)).describe(paths, batch_size=2)
    assert [described[path]["notes"]["summary"] for path in paths] == ["first", "second", "third"]


def test_a_batch_with_missing_notes_is_retried_in_halves(dataset, make_llm):
    paths = [dataset(name) for name in ("a", "b")]
    client = FakeClient(notes("only one"), notes("a again"), notes("b again"))
    described = quiet(make_llm(gemini=client)).describe(paths)
    assert [described[path]["notes"]["summary"] for path in paths] == ["a again", "b again"]


def test_the_opening_seconds_are_sampled_densely():
    assert frame_times(15_000)[:3] == [0, 1000, 3000]
    assert len(frame_times(54_000)) == MAX_FRAMES
    assert frame_times(2500) == [0, 1000]


@pytest.mark.parametrize("path", ["../.env", "/etc/passwd", "media/../../secret"])
def test_a_media_path_cannot_leave_the_dataset(dataset, path):
    with pytest.raises(ValueError, match="outside the dataset"):
        resolve(path)


def test_every_image_of_a_carousel_reaches_the_model():
    evidence = make_evidence()
    evidence.ads["ad_1"]["media_path"] = "media/a.jpg\nmedia/b.jpg\nmedia/c.jpg"
    evidence.ads["ad_2"]["media_path"] = "media/single.jpg"
    shown = {"media/a.jpg": "Tea pouring", "media/c.jpg": "Closing offer", "media/single.jpg": "One mug"}
    view = decision_view(evidence, {path: {"notes": {**NOTE, "summary": text}} for path, text in shown.items()})
    assert "| image 1 of 3: Tea pouring" in view
    assert "| image 3 of 3: Closing offer" in view
    assert "| image: One mug" in view


@pytest.mark.dataset
def test_every_media_file_in_the_dataset_is_found():
    files = [path for path in (DATASET / "media").rglob("*") if path.is_file()]
    assert Tools(as_of="").media_files() == sorted(path.relative_to(DATASET).as_posix() for path in files)
