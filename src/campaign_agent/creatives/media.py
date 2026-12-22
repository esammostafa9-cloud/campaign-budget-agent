"""Images and video frames as small JPEGs for the vision model.

OpenCV decodes MP4 with the FFmpeg build inside its wheel, so nothing has to be installed outside the venv.
"""

from __future__ import annotations

from pathlib import Path

import cv2

MAX_SIDE = 512  # pixels on the long side, to keep vision tokens down


def _jpeg(image) -> bytes:
    height, width = image.shape[:2]
    scale = MAX_SIDE / max(height, width)
    if scale < 1:
        image = cv2.resize(image, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)
    ok, buffer = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 80])
    if not ok:
        raise ValueError("could not encode the frame")
    return buffer.tobytes()


def _open(path: Path) -> cv2.VideoCapture:
    video = cv2.VideoCapture(str(path))
    if not video.isOpened():
        raise FileNotFoundError(f"cannot open video: {path}")
    return video


def video_duration_ms(path: Path) -> int:
    video = _open(path)
    fps, frames = video.get(cv2.CAP_PROP_FPS), video.get(cv2.CAP_PROP_FRAME_COUNT)
    video.release()
    return int(frames / fps * 1000) if fps else 0


def video_frames(path: Path, at_ms: list[int]) -> list[tuple[int, bytes]]:
    """JPEG frames at these timestamps, in ms from the start of the original video."""
    video, frames = _open(path), []
    for ms in sorted(set(at_ms)):
        video.set(cv2.CAP_PROP_POS_MSEC, ms)
        ok, frame = video.read()
        if ok:
            frames.append((ms, _jpeg(frame)))
    video.release()
    return frames


def image_jpeg(path: Path) -> bytes:
    image = cv2.imread(str(path))
    if image is None:
        raise FileNotFoundError(f"cannot read image: {path}")
    return _jpeg(image)
