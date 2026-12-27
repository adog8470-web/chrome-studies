"""Encode the orbiting knot sequence and check format and loop continuity."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
OUT = ROOT / "outputs"
FFMPEG = next((WORK / "pydeps/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"))
BASE = "chrome_gyro" if "--gyro" in sys.argv else "chrome_duet"
FRAMES = WORK / f"{BASE}_frames"
VIDEO = OUT / f"{BASE}_4k60.mp4"
POSTER = OUT / f"{BASE}_preview.png"

def run(*args):
    call = [str(FFMPEG), "-hide_banner", "-nostdin", *map(str,args)]
    return subprocess.run(call, check=True, capture_output=True, text=True).stderr

def psnr(before, after):
    report = run("-i",before,"-i",after,"-lavfi","psnr","-f","null","-")
    return float(re.search(r"average:(\S+)", report)[1])

def frame(n):
    return FRAMES / f"frame_{n:04}.png"

assert all(frame(n).is_file() for n in range(1,961))
assert len(list(FRAMES.glob("frame_*.png"))) == 960
lap_start = psnr(WORK/f"{BASE}_wrap.png",frame(1))
assert lap_start > 80, f"The equivalent lighting and orbit endpoints differ: {lap_start}"
print("Identical-phase source frames PSNR:",lap_start)
print("Source wrap and adjacent-frame PSNR:",
      psnr(frame(960),frame(1)),psnr(frame(1),frame(2)))
run("-n","-framerate",60,"-i",FRAMES/"frame_%04d.png",
    "-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
    "-colorspace","bt709","-color_primaries","bt709","-color_trc","iec61966-2-1",
    "-c:v","libx264","-preset","medium","-crf",10,"-g",120,
    "-an","-movflags","+faststart",VIDEO)
report = run("-xerror","-i",VIDEO,"-map","0:v:0","-f","null","-")
print(report)
assert "Duration: 00:00:16.00" in report
assert re.search(r"Video: h264.*3840x2160.*60 fps",report)
assert re.search(r"frame=\s*960\s+fps=.*L",report)
assert "Audio:" not in report
run("-y","-i",VIDEO,"-vf",r"select=eq(n\,0)+eq(n\,1)+eq(n\,959)",
    "-fps_mode","vfr",WORK/f"{BASE}_decoded_%02d.png")
decoded = [WORK/f"{BASE}_decoded_{i:02}.png" for i in range(1,4)]
print("MP4 wrap and adjacent-frame PSNR:",psnr(decoded[2],decoded[0]),psnr(decoded[0],decoded[1]))
run("-y","-i",frame(117 if BASE=="chrome_gyro" else 38),"-vf","scale=1440:-2:flags=lanczos",
    "-frames:v",1,"-update",1,POSTER)
print("Bytes:",VIDEO.stat().st_size)
