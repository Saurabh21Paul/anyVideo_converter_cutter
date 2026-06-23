"""Video conversion backend built on FFmpeg."""

from .service import (
    ConversionResult,
    VideoConverter,
    VideoConverterError,
    parse_timestamp,
)

__all__ = [
    "ConversionResult",
    "VideoConverter",
    "VideoConverterError",
    "parse_timestamp",
]

