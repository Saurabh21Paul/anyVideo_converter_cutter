# Any Video Converter Backend

A Python backend application for converting, cutting, and splitting videos with FFmpeg.

It works from a file directory address, so you give it the full source video path and the full output path.

## What It Can Do

- Convert one video extension/container to another, for example `.mkv` to `.mp4`
- Trim a video from one timestamp to another
- Split a long video into equal parts, for example 2 hours into 120 one-minute files
- Save only a selected segment range, for example only parts 1 through 10
- Split only inside a selected time range, for example from `00:10:00` to `00:30:00`

## 1. Install FFmpeg

This application uses FFmpeg in the background. Install FFmpeg first.

On Windows:

```powershell
winget install Gyan.FFmpeg
```

After installation, close PowerShell and open it again. Then check:

```powershell
ffmpeg -version
ffprobe -version
```

If both commands show version information, FFmpeg is ready.

## 2. Open The Project Folder

Go to this project folder:

```powershell
cd C:\Users\SAURABH\Desktop\video_converter
```

## 3. Install This Python App

```powershell
pip install --user -e .
```

## 4. Check The App

Run:

```powershell
python -m video_converter.cli --help
```

You should see these commands:

- `convert`
- `cut`
- `split`

## How To Convert A Video

Example: convert `.mkv` to `.mp4`

```powershell
python -m video_converter.cli convert --source "C:\Videos\movie.mkv" --output "C:\Videos\movie.mp4" --overwrite
```

Change the file paths to your own video location.

Example:

```powershell
python -m video_converter.cli convert --source "D:\MyVideos\input.avi" --output "D:\MyVideos\output.mp4" --overwrite
```

## How To Cut A Specific Time Range

Example: cut from `00:10:00` to `00:15:30`

```powershell
python -m video_converter.cli cut --source "C:\Videos\movie.mkv" --output "C:\Videos\clip.mp4" --start 00:10:00 --end 00:15:30 --overwrite
```

This creates one video clip from 10 minutes to 15 minutes 30 seconds.

## How To Split A Video Into Many Parts

Example: split a video into one-minute `.mp4` parts:

```powershell
python -m video_converter.cli split --source "C:\Videos\movie.mkv" --output-dir "C:\Videos\parts" --segment-duration 60 --extension mp4 --overwrite
```

If the video is 2 hours long, this will create about 120 files:

```text
movie_part_0001.mp4
movie_part_0002.mp4
movie_part_0003.mp4
...
movie_part_0120.mp4
```

## How To Save Only Selected Parts

Example: split into one-minute parts, but save only parts 1 to 10:

```powershell
python -m video_converter.cli split --source "C:\Videos\movie.mkv" --output-dir "C:\Videos\parts" --segment-duration 60 --extension mp4 --first-part 1 --last-part 10 --overwrite
```

This means:

- `--segment-duration 60` creates one-minute parts
- `--first-part 1` starts from part 1
- `--last-part 10` stops at part 10
- only 10 files will be saved

## How To Split Only A Specific Time Range

Example: split only from `00:10:00` to `00:20:00` into one-minute files:

```powershell
python -m video_converter.cli split --source "C:\Videos\movie.mkv" --output-dir "C:\Videos\parts" --segment-duration 60 --extension mp4 --start 00:10:00 --end 00:20:00 --overwrite
```

This creates parts only from that selected 10-minute range.

Example: split from `00:10:00` to `00:20:00`, but save only the first 3 parts from that range:

```powershell
python -m video_converter.cli split --source "C:\Videos\movie.mkv" --output-dir "C:\Videos\parts" --segment-duration 60 --extension mp4 --start 00:10:00 --end 00:20:00 --first-part 1 --last-part 3 --overwrite
```

This means:

- part 1 starts at `00:10:00`
- part 2 starts at `00:11:00`
- part 3 starts at `00:12:00`
- it stops after saving part 3

## Command Options

### Convert

```powershell
python -m video_converter.cli convert --source "INPUT_VIDEO_PATH" --output "OUTPUT_VIDEO_PATH" --overwrite
```

### Cut

```powershell
python -m video_converter.cli cut --source "INPUT_VIDEO_PATH" --output "OUTPUT_VIDEO_PATH" --start START_TIME --end END_TIME --overwrite
```

### Split

```powershell
python -m video_converter.cli split --source "INPUT_VIDEO_PATH" --output-dir "OUTPUT_FOLDER" --segment-duration SECONDS --extension mp4 --start START_TIME --end END_TIME --overwrite
```

## Notes

- Timestamps can be seconds (`90`), `MM:SS` (`01:30`), or `HH:MM:SS` (`00:01:30`).
- By default, conversion re-encodes to broadly compatible H.264/AAC video.
- Add `--copy` to commands when you want fast stream copy. Stream copy is faster, but cuts may only be accurate around keyframes.
- Use `--overwrite` if the output file already exists and you want to replace it.
- If the command says FFmpeg is missing, install FFmpeg and restart PowerShell.

## Code Flow Diagram

This section explains how the code works when you run a command.

Example command:

```powershell
python -m video_converter.cli split --source "C:\Videos\movie.mkv" --output-dir "C:\Videos\parts" --segment-duration 60 --extension mp4 --start 00:10:00 --end 00:20:00 --first-part 1 --last-part 5 --overwrite
```

Code flow:

```text
Terminal command
      |
      v
src/video_converter/cli.py
      |
      v
main()
      |
      v
build_parser()
      |
      v
argparse reads command options
      |
      v
VideoConverter(ffmpeg_path, ffprobe_path)
      |
      v
VideoConverter.__init__()
      |
      v
_ensure_tools()
      |
      v
Checks ffmpeg and ffprobe are installed
      |
      v
Command selected: convert / cut / split
      |
      v
For split command:
VideoConverter.split()
      |
      v
_validate_source()
      |
      v
duration_seconds()
      |
      v
Runs ffprobe to read total video duration
      |
      v
parse_timestamp()
      |
      v
Converts start, end, and segment duration into seconds
      |
      v
build_split_segments()
      |
      v
Calculates which parts to create
      |
      v
For each part:
format_seconds()
      |
      v
Build ffmpeg command
      |
      v
_run()
      |
      v
FFmpeg creates output video file
      |
      v
ConversionResult returned
      |
      v
cli.py prints created files
```

## Main Files

### `src/video_converter/cli.py`

This file handles the terminal command.

Important functions:

- `build_parser()`
- `main()`

### `src/video_converter/service.py`

This file contains the actual video conversion logic.

Important functions and classes:

- `VideoConverter`
- `convert()`
- `cut()`
- `split()`
- `duration_seconds()`
- `parse_timestamp()`
- `format_seconds()`
- `build_split_segments()`
- `_run()`

## How `cli.py` Works

### `build_parser()`

This function creates the command-line interface.

It defines these commands:

```text
convert
cut
split
```

It also defines the options for each command.

For example, the split command accepts:

```text
--source
--output-dir
--segment-duration
--extension
--start
--end
--first-part
--last-part
--copy
--overwrite
```

### `main()`

This is the first main function that runs when you execute:

```powershell
python -m video_converter.cli ...
```

What it does:

1. Creates the parser by calling `build_parser()`.
2. Reads the terminal command using `parser.parse_args()`.
3. Creates a `VideoConverter` object.
4. Checks which command the user selected.
5. Calls one of these methods:

```text
converter.convert()
converter.cut()
converter.split()
```

6. Prints the output file paths.
7. If something goes wrong, it prints the error message.

## How `service.py` Works

### `VideoConverter.__init__()`

This runs when this line is called in `cli.py`:

```python
converter = VideoConverter(ffmpeg_path=args.ffmpeg_path, ffprobe_path=args.ffprobe_path)
```

It stores the FFmpeg paths:

```python
self.ffmpeg_path = ffmpeg_path
self.ffprobe_path = ffprobe_path
```

Then it calls:

```python
self._ensure_tools()
```

### `_ensure_tools()`

This checks whether `ffmpeg` and `ffprobe` are available.

If they are missing, the app stops and shows:

```text
Missing required tool(s): ffmpeg, ffprobe
```

### `_validate_source()`

This checks the input video path.

It confirms:

- the source file exists
- the source path is a file, not a folder

If the path is wrong, it shows an error like:

```text
Source file does not exist
```

### `parse_timestamp()`

This converts time text into seconds.

Examples:

```text
90         -> 90 seconds
01:30     -> 90 seconds
00:01:30  -> 90 seconds
00:10:32  -> 632 seconds
```

The rest of the code works with seconds because it is easier for calculations.

### `format_seconds()`

This converts seconds back into FFmpeg time format.

Examples:

```text
90    -> 00:01:30
632   -> 00:10:32
3661  -> 01:01:01
```

FFmpeg understands this format.

### `duration_seconds()`

This function finds the full video duration.

It runs `ffprobe` like this:

```text
ffprobe -v error -show_entries format=duration -of json VIDEO_PATH
```

Then it reads the JSON result and returns the duration in seconds.

### `build_split_segments()`

This function calculates the split parts.

Example:

```text
start = 00:10:00
end = 00:20:00
segment_duration = 60
first_part = 1
last_part = 5
```

The selected range is 10 minutes.

The function calculates:

```text
part 1 -> starts at 00:10:00, duration 60 seconds
part 2 -> starts at 00:11:00, duration 60 seconds
part 3 -> starts at 00:12:00, duration 60 seconds
part 4 -> starts at 00:13:00, duration 60 seconds
part 5 -> starts at 00:14:00, duration 60 seconds
```

It does not start from the beginning of the full video when `--start` is provided.

It starts from the selected range.

### `split()`

This is the main function for splitting video.

Flow inside `split()`:

```text
1. Validate source file
2. Read full video duration
3. Convert segment duration to seconds
4. Convert start and end time to seconds
5. Call build_split_segments()
6. Create output folder if missing
7. Loop over each calculated segment
8. Build an ffmpeg command for that part
9. Run ffmpeg
10. Save output path in result list
11. Return ConversionResult
```

The FFmpeg command created for each part is similar to:

```text
ffmpeg -hide_banner -y -ss START_TIME -i SOURCE_VIDEO -t PART_DURATION -c:v libx264 -preset medium -crf 23 -c:a aac -b:a 192k OUTPUT_FILE
```

### `cut()`

This creates one video clip from a start time to an end time.

Flow:

```text
1. Validate source file
2. Validate output path
3. Convert start and end time to seconds
4. Build ffmpeg command
5. Run ffmpeg
6. Return output file
```

### `convert()`

This converts one video file to another format.

Flow:

```text
1. Validate source file
2. Validate output path
3. Build ffmpeg command
4. Run ffmpeg
5. Return output file
```

### `_run()`

This function actually executes FFmpeg or FFprobe.

It uses Python's `subprocess.run()`.

If FFmpeg succeeds, the app continues.

If FFmpeg fails, `_run()` raises `VideoConverterError` and shows the FFmpeg error message.

## Split Example Explained

Command:

```powershell
python -m video_converter.cli split --source "C:\Videos\movie.mkv" --output-dir "C:\Videos\parts" --segment-duration 60 --extension mp4 --start 00:10:32 --end 00:20:32 --first-part 1 --last-part 5 --overwrite
```

Meaning:

```text
--source              input video file
--output-dir          folder where parts will be saved
--segment-duration    each part is 60 seconds
--extension           output files will be .mp4
--start               begin splitting from 00:10:32
--end                 stop splitting at 00:20:32
--first-part          save from part 1 of selected range
--last-part           save up to part 5 of selected range
--overwrite           replace files if they already exist
```

Output parts:

```text
movie_part_0001.mp4 -> 00:10:32 to 00:11:32
movie_part_0002.mp4 -> 00:11:32 to 00:12:32
movie_part_0003.mp4 -> 00:12:32 to 00:13:32
movie_part_0004.mp4 -> 00:13:32 to 00:14:32
movie_part_0005.mp4 -> 00:14:32 to 00:15:32
```
