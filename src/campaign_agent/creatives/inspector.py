"""Describe each creative once with the vision model, cache the notes, and reuse them for every request.

Notes are keyed by the file's content hash and the vision model. The free vision tier allows few requests a
day, so several creatives share one call; each still gets its own cache entry.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, Field

from campaign_agent.config import paths, prompt
from campaign_agent.creatives import media
from campaign_agent.llm import LLM, InvalidModelOutput
from campaign_agent.llm.messages import image_part

NOTES_VERSION = 2  # raise it when the prompt or schema changes, so that old notes are not reused
MAX_FRAMES = 6
BATCH_SIZE = 8


class FrameNote(BaseModel):
    t_ms: int = Field(description="timestamp of the frame in ms from the start of the video (0 for an image)")
    shown: str = Field(description="what is visible: product, people, objects, setting")
    on_screen_text: str = Field(description="exact text visible in the frame, or empty")


class CreativeNotes(BaseModel):
    summary: str = Field(description="one or two factual sentences on what the creative shows")
    product_shown: str = Field(description="the product or service shown, or 'not shown'")
    product_first_visible_ms: int | None = Field(description="first timestamp where the product is visible, or null")
    offer_or_cta_text: str = Field(description="offer or call-to-action text visible in the creative, or empty")
    on_screen_language: str = Field(description="language of the on-screen text, or 'none'")
    frames: list[FrameNote]


class LabelledNotes(CreativeNotes):
    creative_id: str = Field(description="the creative's label, exactly as given, e.g. C1")


class BatchNotes(BaseModel):
    creatives: list[LabelledNotes]


@dataclass(frozen=True)
class Creative:
    media_path: str
    digest: str
    duration_ms: int | None  # None for a still image
    frames: list[tuple[int, bytes]]


def frame_times(duration_ms: int) -> list[int]:
    """The opening seconds densely, because openings are what gets tested, then evenly to the end."""
    early = [t for t in (0, 1000, 3000) if t < duration_ms]
    rest = MAX_FRAMES - len(early)
    tail = [int(3000 + (duration_ms - 3500) * (i + 1) / rest) for i in range(rest)] if duration_ms > 4000 else []
    return sorted({*early, *tail})[:MAX_FRAMES]


def resolve(media_path: str) -> Path:
    """The media file, refusing any path that would leave the dataset folder."""
    root = paths().dataset
    path = (root / media_path).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"media path outside the dataset folder: {media_path!r}")
    return path


def _digest(media_path: str) -> str:
    return hashlib.sha256(resolve(media_path).read_bytes()).hexdigest()[:20]


def _load(media_path: str) -> Creative:
    path = resolve(media_path)
    if path.suffix.lower() == ".mp4":
        duration = media.video_duration_ms(path)
        return Creative(media_path, _digest(media_path), duration, media.video_frames(path, frame_times(duration)))
    return Creative(media_path, _digest(media_path), None, [(0, media.image_jpeg(path))])


class CreativeInspector:
    def __init__(self, llm: LLM, log: Callable[[str], None] = print):
        self._llm, self._log = llm, log
        self._model = llm.model_for("vision")

    def _note_path(self, digest: str) -> Path:
        return paths().creative_notes / f"{digest}-{self._model.replace('/', '_')}-v{NOTES_VERSION}.json"

    def cached(self, media_path: str) -> dict | None:
        path = self._note_path(_digest(media_path))
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def cached_notes(self, media_paths: list[str]) -> dict[str, dict]:
        """Notes for the files already described. Makes no model call."""
        found = {path: self.cached(path) for path in media_paths}
        return {path: note for path, note in found.items() if note}

    def describe(self, media_paths: list[str], batch_size: int = BATCH_SIZE) -> dict[str, dict]:
        """Describe every file that has no notes yet. A failed batch is retried in halves."""
        todo = [path for path in dict.fromkeys(media_paths) if not self.cached(path)]
        for start in range(0, len(todo), batch_size):
            batch = todo[start : start + batch_size]
            try:
                self._describe_batch([_load(path) for path in batch])
                self._log(f"described {start + len(batch)}/{len(todo)} creatives")
            except InvalidModelOutput as error:
                self._log(f"batch of {len(batch)} failed ({str(error)[:120]})")
                if len(batch) > 1:
                    self.describe(batch, batch_size=(len(batch) + 1) // 2)
        return self.cached_notes(media_paths)

    def _describe_batch(self, creatives: list[Creative]) -> None:
        content = [{"type": "text", "text": prompt("inspect_creatives").replace("{n}", str(len(creatives)))}]
        for number, creative in enumerate(creatives, 1):
            kind = "image" if creative.duration_ms is None else f"video, {len(creative.frames)} frames"
            content.append({"type": "text", "text": f"Creative C{number} ({kind}):"})
            for ms, jpeg in creative.frames:
                content += [{"type": "text", "text": f"C{number} frame at {ms} ms:"}, image_part(jpeg)]
        reply, meta = self._llm.chat_json(
            "vision",
            [{"role": "user", "content": content}],
            BatchNotes,
            purpose="creative-inspect",
            max_tokens=16_000,  # thinking counts towards this limit
        )
        notes = {note.creative_id.strip().upper(): note for note in reply.creatives}
        missing = [f"C{n}" for n in range(1, len(creatives) + 1) if f"C{n}" not in notes]
        if missing:
            raise InvalidModelOutput(f"the vision reply has no notes for {missing}")
        paths().creative_notes.mkdir(parents=True, exist_ok=True)
        for number, creative in enumerate(creatives, 1):
            record = {
                "media_path": creative.media_path,
                "sha256_20": creative.digest,
                "duration_ms": creative.duration_ms,
                "frames_ms": [ms for ms, _ in creative.frames],
                "model": meta.model,
                "notes": notes[f"C{number}"].model_dump(exclude={"creative_id"}),
            }
            self._note_path(creative.digest).write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
