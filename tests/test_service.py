from __future__ import annotations

import pytest

from video_converter.service import build_split_segments, format_seconds, parse_timestamp


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("90", 90.0),
        ("01:30", 90.0),
        ("00:01:30", 90.0),
        (120, 120.0),
        (12.5, 12.5),
    ],
)
def test_parse_timestamp(value: str | int | float, expected: float) -> None:
    assert parse_timestamp(value) == expected


def test_parse_timestamp_rejects_bad_format() -> None:
    with pytest.raises(ValueError):
        parse_timestamp("1:2:3:4")


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (90, "00:01:30"),
        (3661, "01:01:01"),
        (12.5, "00:00:12.500"),
    ],
)
def test_format_seconds(seconds: float, expected: str) -> None:
    assert format_seconds(seconds) == expected


def test_build_split_segments_uses_selected_range() -> None:
    segments = build_split_segments(
        video_duration=7200,
        segment_duration=60,
        range_start=600,
        range_end=900,
        first_part=1,
        last_part=3,
    )

    assert [(segment.part_number, segment.start_seconds, segment.duration_seconds) for segment in segments] == [
        (1, 600, 60),
        (2, 660, 60),
        (3, 720, 60),
    ]


def test_build_split_segments_applies_first_part_inside_selected_range() -> None:
    segments = build_split_segments(
        video_duration=7200,
        segment_duration=60,
        range_start=600,
        range_end=900,
        first_part=2,
        last_part=3,
    )

    assert [(segment.part_number, segment.start_seconds, segment.duration_seconds) for segment in segments] == [
        (2, 660, 60),
        (3, 720, 60),
    ]
