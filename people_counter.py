from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Generator, Optional, Tuple

import cv2
import numpy as np

from config.terminals import TERMINALS, TerminalConfig

try:
    from ultralytics import YOLO
except Exception:
    YOLO = None  # type: ignore


@dataclass
class TerminalStatus:
    timestamp_iso: str
    people_count: int
    inference_ms: int
    source: str
    video_available: bool
    model_available: bool


class TerminalVideoProcessor:
    def __init__(
        self,
        terminal_id: str,
        config: TerminalConfig,
        resize: Tuple[int, int] = (960, 540),
    ) -> None:
        self.terminal_id = terminal_id
        self.config = config
        self.video_path = Path(config["video"])
        self.model_path = Path(config["model"])
        self.resize = resize
        self.conf = float(config.get("conf", 0.18))

        self._lock = threading.Lock()
        self._cap: Optional[cv2.VideoCapture] = None
        self._model = None
        self._tick = 0

        self.last_status = TerminalStatus(
            timestamp_iso=datetime.now().isoformat(),
            people_count=0,
            inference_ms=0,
            source="Starting demo feed",
            video_available=self.video_path.exists(),
            model_available=self.model_path.exists(),
        )

    def _load_video(self) -> bool:
        if self._cap is not None:
            return self._cap.isOpened()

        if not self.video_path.exists():
            return False

        self._cap = cv2.VideoCapture(str(self.video_path))
        return bool(self._cap and self._cap.isOpened())

    def _load_model(self) -> bool:
        if self._model is not None:
            return True

        if YOLO is None or not self.model_path.exists():
            return False

        self._model = YOLO(str(self.model_path))
        return True

    def _read_video_frame(self) -> Optional[np.ndarray]:
        if not self._load_video():
            return None

        assert self._cap is not None

        ok, frame = self._cap.read()

        if not ok or frame is None:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self._cap.read()

        return frame if ok else None

    def _synthetic_frame(self) -> tuple[np.ndarray, int, str, int]:
        start = time.perf_counter()

        width, height = self.resize
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:] = (14, 23, 36)

        self._tick += 1
        crowd = 32 + int(18 * math.sin(self._tick / 14)) + (self._tick % 10)
        crowd = max(12, min(90, crowd))

        title = f"{self.config['name'].upper()} DEMO FEED"
        note = "Fallback mode: add video file + yolo11m.pt for real detection"

        cv2.putText(frame, title, (32, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 2)
        cv2.putText(frame, note, (32, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (185, 198, 216), 1)

        cols = 12

        for i in range(crowd):
            row = i // cols
            col = i % cols

            x = 52 + col * 70 + int(6 * math.sin((self._tick + i) / 5))
            y = 145 + row * 42

            if y > height - 55:
                break

            cv2.circle(frame, (x, y), 11, (61, 184, 164), -1)
            cv2.rectangle(frame, (x - 7, y + 12), (x + 7, y + 33), (252, 211, 77), -1)

        visible = min(crowd, cols * max(1, (height - 190) // 42))
        inference_ms = int((time.perf_counter() - start) * 1000)

        return frame, visible, "Demo simulation", inference_ms

    def _infer_people(self, frame: np.ndarray) -> tuple[np.ndarray, int, str, int]:
        model_loaded = self._load_model()

        resized = cv2.resize(frame, self.resize)

        if not model_loaded:
            count = self._estimate_count_without_model(resized)
            return resized, count, f"{self.config['name']} video without model", 0

        start = time.perf_counter()

        results = self._model(resized, classes=[0], conf=self.conf, verbose=False)

        people_count = 0
        annotated = resized.copy()

        for result in results:
            if result.boxes is None:
                continue

            for box in result.boxes:
                x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                people_count += 1

                cv2.rectangle(annotated, (x1, y1), (x2, y2), (61, 184, 164), 2)
                cv2.putText(
                    annotated,
                    "person",
                    (x1, max(18, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (61, 184, 164),
                    2,
                )

        inference_ms = int((time.perf_counter() - start) * 1000)

        return annotated, people_count, f"{self.config['name']} video", inference_ms

    def _estimate_count_without_model(self, frame: np.ndarray) -> int:
        self._tick += 1
        base = 28 if self.terminal_id == "pitx" else 18
        wave = int(10 * math.sin(self._tick / 12))
        return max(5, base + wave + (self._tick % 6))

    def next_frame_jpeg(self) -> bytes:
        with self._lock:
            raw_frame = self._read_video_frame()
            video_available = raw_frame is not None
            model_available = YOLO is not None and self.model_path.exists()

            if raw_frame is None:
                frame, people_count, source, inference_ms = self._synthetic_frame()
            else:
                frame, people_count, source, inference_ms = self._infer_people(raw_frame)

            self._draw_overlay(frame, people_count, source, model_available)

            self.last_status = TerminalStatus(
                timestamp_iso=datetime.now().isoformat(),
                people_count=people_count,
                inference_ms=inference_ms,
                source=source,
                video_available=video_available,
                model_available=model_available,
            )

            ok, jpeg = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 84])

            if not ok:
                raise RuntimeError("Unable to encode video frame.")

            return jpeg.tobytes()

    def _draw_overlay(self, frame: np.ndarray, people_count: int, source: str, model_available: bool) -> None:
        overlay = frame.copy()

        cv2.rectangle(overlay, (18, 18), (435, 96), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.48, frame, 0.52, 0, frame)

        cv2.putText(
            frame,
            f"{self.config['short_name']} COUNT: {people_count}",
            (34, 52),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (255, 255, 255),
            2,
        )

        model_text = "YOLO active" if model_available else "Video mode"
        cv2.putText(
            frame,
            model_text,
            (34, 82),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (185, 198, 216),
            1,
        )

        cv2.circle(frame, (405, 42), 8, (0, 0, 255), -1)

    def mjpeg_stream(self, fps_cap: float = 5.0) -> Generator[bytes, None, None]:
        min_dt = 1.0 / max(fps_cap, 1.0)

        while True:
            start = time.perf_counter()
            frame = self.next_frame_jpeg()

            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"

            elapsed = time.perf_counter() - start

            if elapsed < min_dt:
                time.sleep(min_dt - elapsed)


processors = {
    terminal_id: TerminalVideoProcessor(terminal_id, config)
    for terminal_id, config in TERMINALS.items()
}