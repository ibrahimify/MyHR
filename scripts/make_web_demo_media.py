"""Convert a genuine browser capture to MP4 and GIF at its original playback speed.

Run after record_web_demo.cjs. Set FFMPEG_BIN if ffmpeg is not on PATH;
the private .scratch/web-demo-tools imageio-ffmpeg installation is supported.
Raw recording stays ignored; only finished artifacts and safe provenance publish.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / '.scratch/web-demo'
OUT = ROOT / 'docs/media/web'

def run(args):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True, text=True).stdout

def main():
    ffmpeg = os.environ.get('FFMPEG_BIN') or shutil.which('ffmpeg')
    if not ffmpeg:
        sys.path.insert(0, str(ROOT / '.scratch/web-demo-tools'))
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    meta = json.loads((SCRATCH/'capture.json').read_text())
    raw = ROOT/meta.pop('raw_path')
    # Chromium WebM has no reliable duration header; decode to derive final time.
    info = subprocess.run([ffmpeg,'-hide_banner','-i',str(raw),'-f','null','-'],capture_output=True,text=True,check=True).stderr
    import re
    times = re.findall(r'time=(\d+):(\d+):(\d+(?:\.\d+)?)', info)
    if not times:
        raise RuntimeError('Could not measure raw recording')
    h,m,s = times[-1]
    duration = int(h)*3600+int(m)*60+float(s)
    OUT.mkdir(parents=True,exist_ok=True)
    mp4,gif = OUT/'myhr-web-demo.mp4', OUT/'myhr-web-demo.gif'
    run(['node', ROOT/'scripts/render_web_demo_frame.cjs'])
    frame=SCRATCH/'browser-frame.png'
    # Keep natural pacing. Do not compress a complete workflow into a fixed duration.
    run([ffmpeg,'-hide_banner','-loglevel','error','-y','-i',raw,'-loop','1','-i',frame,'-filter_complex','[0:v]setpts=PTS-STARTPTS,fps=30[content];[1:v][content]overlay=0:76:shortest=1','-an','-c:v','libx264','-preset','medium','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart',mp4])
    run([ffmpeg,'-hide_banner','-loglevel','error','-y','-i',mp4,'-filter_complex','fps=8,scale=960:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3','-loop','0',gif])
    from PIL import Image
    with Image.open(gif) as im:
        gif_duration=0
        for i in range(im.n_frames):
            im.seek(i);gif_duration+=im.info.get('duration',0)
        gif_frames=im.n_frames
    assert abs(gif_duration/1000-duration)<0.5, (gif_duration,duration)
    probe=subprocess.run([ffmpeg,'-hide_banner','-i',str(mp4)],capture_output=True,text=True).stderr
    match=re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)',probe)
    assert match, probe
    h,m,s=match.groups(); output_duration=int(h)*3600+int(m)*60+float(s)
    assert abs(output_duration-duration)<0.2, (output_duration,duration)
    files={p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in (mp4,gif)}
    provenance={'artifact':'MyHR web demonstration','source':meta,'capture':'Actual Playwright Chromium page video. Hosted login shown without authentication, followed by isolated local demo services. Illustrative browser frame and tab labels added in post-processing; not a native desktop/window recording.','editing':{'continuous_recording':True,'raw_duration_s':duration,'output_duration_s':output_duration,'mp4_fps':30,'gif_frames':gif_frames,'gif_fps':8,'gif_duration_s':gif_duration/1000,'retiming':'None. Original playback speed. An illustrative browser frame is added around the continuous application video; application pixels are not fabricated.'},'files':files,'ffmpeg':run([ffmpeg,'-version']).splitlines()[0],'limits':['Demonstration media does not establish hosted onboarding, process recovery or native desktop acceptance.','No research experiment or personnel decision is shown.']}
    (OUT/'myhr-web-demo.provenance.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'duration_s':output_duration,'gif_frames':gif_frames,'files':files}))

if __name__ == '__main__':
    main()
