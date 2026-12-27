"""Pull back the nested-ring wallpaper and verify the delivered MP4."""
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
work = root / "work"
outputs = root / "outputs"
ffmpeg = next((work/"pydeps/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"))
original = outputs/"chrome_gyro_4k60.mp4"
video = outputs/"chrome_gyro_smaller_4k60.mp4"
poster = outputs/"chrome_gyro_smaller_preview.png"

def run(*args):
    return subprocess.run([str(ffmpeg),"-hide_banner","-nostdin",*map(str,args)],
                          check=True,capture_output=True)

run("-n","-i",original,"-map","0:v:0","-an",
    "-vf","scale=3328:1872:flags=lanczos,pad=3840:2160:256:144:white",
    "-colorspace","bt709","-color_primaries","bt709","-color_trc","iec61966-2-1",
    "-c:v","libx264","-preset","medium","-crf",10,"-g",120,
    "-pix_fmt","yuv420p","-movflags","+faststart",video)

report = run("-xerror","-i",video,"-map","0:v:0","-f","null","-").stderr.decode()
assert "Duration: 00:00:16.00" in report
assert re.search(r"Video: h264.*3840x2160.*60 fps",report)
assert re.search(r"frame=\s*960\s+fps=.*L",report)
assert "Audio:" not in report

first, second, last = (work/f"gyro_smaller_check_{i}.png" for i in range(1,4))
run("-y","-i",video,"-vf",r"select=eq(n\,0)+eq(n\,1)+eq(n\,959)",
    "-fps_mode","vfr",work/"gyro_smaller_check_%d.png")
def psnr(a,b):
    stats = run("-i",a,"-i",b,"-lavfi","psnr","-f","null","-").stderr.decode()
    return float(re.search(r"average:(\S+)",stats)[1])

seam, adjacent = psnr(last,first),psnr(first,second)
assert abs(seam-adjacent) < 1.0

# Validate the reframe has a white background at the new and former margins.
for x,y in ((0,0),(256,144),(3836,2156)):
    rgb = run("-i",video,"-vf",f"crop=4:4:{x}:{y},format=rgb24",
              "-frames:v",1,"-f","rawvideo","-").stdout
    assert rgb == b"\xff"*48
run("-n","-ss","1.933333333","-i",video,"-vf","scale=1440:-2:flags=lanczos",
    "-frames:v",1,"-update",1,poster)
print("Verified 3840x2160, 60 fps, 960 frames, 16 seconds, silent.")
print(f"Loop transition {seam:.2f} dB; adjacent transition {adjacent:.2f} dB.")
print(f"File size: {video.stat().st_size:,} bytes.")
