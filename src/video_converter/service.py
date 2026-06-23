from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


class VideoConverterError(RuntimeError):
    """Raised when validation or an FFmpeg command fails."""


@dataclass(frozen=True)
class ConversionResult:
    outputs: list[Path]
    command_count: int


@dataclass(frozen=True)
class SplitSegment:
    part_number: int
    start_seconds: float
    duration_seconds: float


def parse_timestamp(value: str | int | float | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        seconds = float(value)
        if seconds < 0:
            raise ValueError("Timestamp cannot be negative.")
        return seconds

    text = value.strip()
    if not text:
        raise ValueError("Timestamp cannot be empty.")
    if text.replace(".", "", 1).isdigit():
        return float(text)

    parts = text.split(":")
    if len(parts) not in {2, 3}:
        raise ValueError(f"Invalid timestamp: {value!r}. Use seconds, MM:SS, or HH:MM:SS.")

    numbers = [float(part) for part in parts]
    if any(number < 0 for number in numbers):
        raise ValueError("Timestamp cannot be negative.")
    if len(numbers) == 2:
        minutes, seconds = numbers
        return minutes * 60 + seconds

    hours, minutes, seconds = numbers
    return hours * 3600 + minutes * 60 + seconds


def format_seconds(seconds: float) -> str:
    whole = int(seconds)
    millis = int(round((seconds - whole) * 1000))
    hours, remainder = divmod(whole, 3600)
    minutes, secs = divmod(remainder, 60)
    if millis:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def build_split_segments(
    *,
    video_duration: float,
    segment_duration: float,
    range_start: float = 0.0,
    range_end: float | None = None,
    first_part: int = 1,
    last_part: int | None = None,
) -> list[SplitSegment]:
    if segment_duration <= 0:
        raise VideoConverterError("Segment duration must be greater than zero.")
    if range_start < 0:
        raise VideoConverterError("Start time cannot be negative.")
    if range_start >= video_duration:
        raise VideoConverterError("Start time is outside the video duration.")

    effective_end = video_duration if range_end is None else min(range_end, video_duration)
    if effective_end <= range_start:
        raise VideoConverterError("End time must be greater than start time.")

    selected_duration = effective_end - range_start
    total_parts = math.ceil(selected_duration / segment_duration)
    if first_part < 1:
        raise VideoConverterError("first_part must be 1 or greater.")
    if last_part is None:
        last_part = total_parts
    if last_part < first_part:
        raise VideoConverterError("last_part must be greater than or equal to first_part.")
    if first_part > total_parts:
        raise VideoConverterError(f"first_part is outside the selected range. Total parts: {total_parts}.")

    final_part = min(last_part, total_parts)
    segments: list[SplitSegment] = []
    for part_number in range(first_part, final_part + 1):
        offset = (part_number - 1) * segment_duration
        part_start = range_start + offset
        part_duration = min(segment_duration, selected_duration - offset)
        segments.append(
            SplitSegment(
                part_number=part_number,
                start_seconds=part_start,
                duration_seconds=part_duration,
            )
        )
    return segments


class VideoConverter:
    def __init__(self, ffmpeg_path: str = "ffmpeg", ffprobe_path: str = "ffprobe") -> None:
        self.ffmpeg_path = self._resolve_tool(ffmpeg_path)
        self.ffprobe_path = self._resolve_tool(ffprobe_path)
        self._ensure_tools()

    def convert(
        self,
        source: str | Path,
        output: str | Path,
        *,
        copy_streams: bool = False,
        overwrite: bool = False,
    ) -> ConversionResult:
        source_path = self._validate_source(source)
        output_path = Path(output).expanduser().resolve()
        self._prepare_output(output_path, overwrite=overwrite)

        command = [self.ffmpeg_path, "-hide_banner", "-y" if overwrite else "-n", "-i", str(source_path)]
        command.extend(self._codec_args(copy_streams))
        command.append(str(output_path))
        self._run(command)
        return ConversionResult(outputs=[output_path], command_count=1)

    def cut(
        self,
        source: str | Path,
        output: str | Path,
        *,
        start: str | int | float | None = None,
        end: str | int | float | None = None,
        copy_streams: bool = False,
        overwrite: bool = False,
    ) -> ConversionResult:
        source_path = self._validate_source(source)
        output_path = Path(output).expanduser().resolve()
        self._prepare_output(output_path, overwrite=overwrite)

        start_seconds = parse_timestamp(start) or 0.0
        end_seconds = parse_timestamp(end)
        if end_seconds is not None and end_seconds <= start_seconds:
            raise VideoConverterError("End time must be greater than start time.")

        command = [self.ffmpeg_path, "-hide_banner", "-y" if overwrite else "-n"]
        if start_seconds:
            command.extend(["-ss", format_seconds(start_seconds)])
        command.extend(["-i", str(source_path)])
        if end_seconds is not None:
            command.extend(["-t", format_seconds(end_seconds - start_seconds)])
        command.extend(self._codec_args(copy_streams))
        command.append(str(output_path))
        self._run(command)
        return ConversionResult(outputs=[output_path], command_count=1)

    def split(
        self,
        source: str | Path,
        output_dir: str | Path,
        *,
        segment_duration: str | int | float,
        extension: str,
        start: str | int | float | None = None,
        end: str | int | float | None = None,
        first_part: int = 1,
        last_part: int | None = None,
        copy_streams: bool = False,
        overwrite: bool = False,
    ) -> ConversionResult:
        source_path = self._validate_source(source)
        duration = self.duration_seconds(source_path)
        segment_seconds = parse_timestamp(segment_duration)
        if segment_seconds is None or segment_seconds <= 0:
            raise VideoConverterError("Segment duration must be greater than zero.")

        range_start = parse_timestamp(start) or 0.0
        range_end = parse_timestamp(end)
        segments = build_split_segments(
            video_duration=duration,
            segment_duration=segment_seconds,
            range_start=range_start,
            range_end=range_end,
            first_part=first_part,
            last_part=last_part,
        )

        normalized_extension = extension.lstrip(".")
        if not normalized_extension:
            raise VideoConverterError("Extension cannot be empty.")

        directory = Path(output_dir).expanduser().resolve()
        directory.mkdir(parents=True, exist_ok=True)

        outputs: list[Path] = []
        for segment in segments:
            output_path = directory / f"{source_path.stem}_part_{segment.part_number:04d}.{normalized_extension}"
            self._prepare_output(output_path, overwrite=overwrite)
            command = [
                self.ffmpeg_path,
                "-hide_banner",
                "-y" if overwrite else "-n",
                "-ss",
                format_seconds(segment.start_seconds),
                "-i",
                str(source_path),
                "-t",
                format_seconds(segment.duration_seconds),
            ]
            command.extend(self._codec_args(copy_streams))
            command.append(str(output_path))
            self._run(command)
            outputs.append(output_path)

        return ConversionResult(outputs=outputs, command_count=len(outputs))

    def duration_seconds(self, source: str | Path) -> float:
        source_path = self._validate_source(source)
        command = [
            self.ffprobe_path,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(source_path),
        ]
        completed = self._run(command)
        try:
            payload = json.loads(completed.stdout)
            return float(payload["format"]["duration"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise VideoConverterError(f"Could not read duration for {source_path}.") from exc

    def _ensure_tools(self) -> None:
        missing = [tool for tool in [self.ffmpeg_path, self.ffprobe_path] if shutil.which(tool) is None]
        if missing:
            joined = ", ".join(missing)
            raise VideoConverterError(
                f"Missing required tool(s): {joined}. Install FFmpeg and make sure ffmpeg/ffprobe are on PATH."
            )

    def _resolve_tool(self, tool: str) -> str:
        discovered = shutil.which(tool)
        if discovered is not None:
            return discovered

        executable = tool if tool.lower().endswith(".exe") else f"{tool}.exe"
        local_app_data = os.environ.get("LOCALAPPDATA")
        search_roots = [
            Path(local_app_data) / "Microsoft" / "WinGet" / "Packages" if local_app_data else None,
            Path("C:/Program Files"),
            Path("C:/Program Files (x86)"),
        ]
        for root in search_roots:
            if root is None or not root.exists():
                continue
            matches = list(root.glob(f"**/bin/{executable}"))
            if matches:
                return str(matches[0])

        return tool

    def _validate_source(self, source: str | Path) -> Path:
        source_path = Path(source).expanduser().resolve()
        if not source_path.exists():
            raise VideoConverterError(f"Source file does not exist: {source_path}")
        if not source_path.is_file():
            raise VideoConverterError(f"Source path is not a file: {source_path}")
        return source_path

    def _prepare_output(self, output: Path, *, overwrite: bool) -> None:
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists() and not overwrite:
            raise VideoConverterError(f"Output already exists. Use --overwrite to replace it: {output}")

    def _codec_args(self, copy_streams: bool) -> list[str]:
        if copy_streams:
            return ["-c", "copy"]
        return ["-c:v", "libx264", "-preset", "medium", "-crf", "23", "-c:a", "aac", "-b:a", "192k"]

    def _run(self, command: Iterable[str]) -> subprocess.CompletedProcess[str]:
        completed = subprocess.run(
            list(command),
            capture_output=True,
            check=False,
            text=True,
        )
        if completed.returncode != 0:
            details = completed.stderr.strip() or completed.stdout.strip()
            raise VideoConverterError(details)
        return completed
