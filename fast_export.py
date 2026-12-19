"""Render the 9:16 reel of tulip_bouquet.py in parallel chunks, then join them."""
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

SCRIPT_DIR = Path(sys.argv[1]).resolve()
JOBS = int(sys.argv[2]) if len(sys.argv) > 2 else max(1, (os.cpu_count() or 2) - 1)
WORK = Path(__file__).resolve().parent / "chunks"


def setup():
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    sys.path.insert(0, str(SCRIPT_DIR))
    import tulip_bouquet as tb
    tb.REEL = True
    tb.CHAR_SIZE = tb.REEL_CHAR_SIZE
    tb.WIDTH = tb.REEL_SIZE[0]
    tb.HEIGHT = tb.REEL_SIZE[1] - round(tb.REEL_SIZE[1] * tb.CODE_SHARE)
    tb.VIEW_WIDTH = tb.VIEW_HEIGHT * tb.WIDTH / tb.HEIGHT
    return tb


def render(job):
    index, start, stop = job
    tb = setup()
    import imageio.v2 as imageio
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    w, h = (2 * round(v * tb.VIDEO_SCALE / 2) for v in tb.REEL_SIZE)
    reel = tb.CodeReel(w, h)
    path = WORK / f"part_{index:02d}.mp4"
    writer = imageio.get_writer(str(path), fps=tb.FPS, codec="libx264", quality=None,
                                pixelformat="yuv420p", macro_block_size=2,
                                ffmpeg_params=["-crf", "14", "-preset", "fast", "-tune", "animation",
                                               "-profile:v", "high", "-colorspace", "bt709",
                                               "-color_primaries", "bt709", "-color_trc", "bt709"])
    for f in range(start, stop):
        canvas = reel.draw(f / tb.FPS)
        writer.append_data(pygame.surfarray.array3d(canvas).swapaxes(0, 1).copy())
    writer.close()
    pygame.quit()
    return path


def main():
    tb = setup()
    total = round(tb.REEL_SECONDS * tb.FPS)
    WORK.mkdir(exist_ok=True)
    for old in WORK.glob("*"):
        old.unlink()
    bounds = [round(total * i / JOBS) for i in range(JOBS + 1)]
    jobs = [(i, bounds[i], bounds[i + 1]) for i in range(JOBS)]
    with ProcessPoolExecutor(JOBS) as pool:
        parts = list(pool.map(render, jobs))
    listing = WORK / "list.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
    import imageio_ffmpeg
    out_dir = SCRIPT_DIR.parent / tb.VIDEO_FOLDER
    out_dir.mkdir(exist_ok=True)
    out = out_dir / "tulip_bouquet_reel.mp4"
    temp = out.with_suffix(".part.mp4")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(temp)], check=True)
    temp.replace(out)
    print(f"saved {out} ({total} frames, {JOBS} jobs)")


if __name__ == "__main__":
    main()
