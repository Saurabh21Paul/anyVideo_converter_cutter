from __future__ import annotations

import argparse
from pathlib import Path

from .service import VideoConverter, VideoConverterError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Convert, cut, and split videos with FFmpeg.")
    parser.add_argument("--ffmpeg-path", default="ffmpeg", help="Path to ffmpeg executable.")
    parser.add_argument("--ffprobe-path", default="ffprobe", help="Path to ffprobe executable.")

    subparsers = parser.add_subparsers(dest="command", required=True)

    convert = subparsers.add_parser("convert", help="Convert a source video to another output file.")
    convert.add_argument("--source", required=True, help="Source video file path.")
    convert.add_argument("--output", required=True, help="Output video file path.")
    convert.add_argument("--copy", action="store_true", help="Copy streams instead of re-encoding.")
    convert.add_argument("--overwrite", action="store_true", help="Overwrite output files.")

    cut = subparsers.add_parser("cut", help="Cut one clip from a source video.")
    cut.add_argument("--source", required=True, help="Source video file path.")
    cut.add_argument("--output", required=True, help="Output video file path.")
    cut.add_argument("--start", default="0", help="Start time: seconds, MM:SS, or HH:MM:SS.")
    cut.add_argument("--end", required=True, help="End time: seconds, MM:SS, or HH:MM:SS.")
    cut.add_argument("--copy", action="store_true", help="Copy streams instead of re-encoding.")
    cut.add_argument("--overwrite", action="store_true", help="Overwrite output files.")

    split = subparsers.add_parser("split", help="Split a source video into equal length parts.")
    split.add_argument("--source", required=True, help="Source video file path.")
    split.add_argument("--output-dir", required=True, help="Directory where parts will be saved.")
    split.add_argument("--segment-duration", required=True, help="Part length: seconds, MM:SS, or HH:MM:SS.")
    split.add_argument("--extension", required=True, help="Output extension, for example mp4 or mkv.")
    split.add_argument("--start", default="0", help="Range start time: seconds, MM:SS, or HH:MM:SS.")
    split.add_argument("--end", help="Range end time: seconds, MM:SS, or HH:MM:SS.")
    split.add_argument("--first-part", type=int, default=1, help="First part number to save, starting at 1.")
    split.add_argument("--last-part", type=int, help="Last part number to save.")
    split.add_argument("--copy", action="store_true", help="Copy streams instead of re-encoding.")
    split.add_argument("--overwrite", action="store_true", help="Overwrite output files.")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        converter = VideoConverter(ffmpeg_path=args.ffmpeg_path, ffprobe_path=args.ffprobe_path)
        if args.command == "convert":
            result = converter.convert(
                args.source,
                args.output,
                copy_streams=args.copy,
                overwrite=args.overwrite,
            )
        elif args.command == "cut":
            result = converter.cut(
                args.source,
                args.output,
                start=args.start,
                end=args.end,
                copy_streams=args.copy,
                overwrite=args.overwrite,
            )
        elif args.command == "split":
            result = converter.split(
                args.source,
                args.output_dir,
                segment_duration=args.segment_duration,
                extension=args.extension,
                start=args.start,
                end=args.end,
                first_part=args.first_part,
                last_part=args.last_part,
                copy_streams=args.copy,
                overwrite=args.overwrite,
            )
        else:
            parser.error(f"Unknown command: {args.command}")

        print(f"Created {len(result.outputs)} file(s):")
        for output in result.outputs:
            print(Path(output))
        return 0
    except VideoConverterError as exc:
        parser.exit(status=1, message=f"Error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
