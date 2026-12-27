"""Render the USD tour with Isaac Sim RTX and stream 8-bit RGB frames to FFmpeg."""
import argparse
from pathlib import Path
import subprocess
import shutil

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--stills', type=Path, help='save seven review frames here instead of a movie')
parser.add_argument('--output', type=Path, default=ROOT/'renders'/'G_motor.mp4')
parser.add_argument('--width', type=int, default=1920)
parser.add_argument('--samples', type=int, default=8, help='RTX subframes per video frame')
args = parser.parse_args()
if args.width % 32 or args.width < 320 or args.samples < 1:
    parser.error('Use a width divisible by 32 and a positive sample count')
if not args.stills and not shutil.which('ffmpeg'):
    parser.error('Install FFmpeg with libx264 to render video')
size = (args.width, args.width*9//16)
from isaacsim import SimulationApp
app = SimulationApp({'headless': True, 'width': size[0], 'height': size[1],
                     'renderer': 'RayTracedLighting', 'multi_gpu': False})
proc = None
try:
    import omni.usd
    import omni.timeline
    import omni.replicator.core as rep
    from PIL import Image
    ctx = omni.usd.get_context()
    if not ctx.open_stage(str(ROOT / 'scenes/G_motor_showcase.usda')):
        raise RuntimeError('Could not open the showcase')
    for _ in range(36):
        app.update()
    stage = ctx.get_stage()
    fps = int(stage.GetTimeCodesPerSecond())
    frames = int(stage.GetEndTimeCode())
    timeline = omni.timeline.get_timeline_interface()
    timeline.pause()
    rp = rep.create.render_product('/World/Tour', size)
    rgb = rep.AnnotatorRegistry.get_annotator('rgb')
    rgb.attach([rp])
    for _ in range(44):
        app.update()
    if args.stills:
        args.stills.mkdir(parents=True, exist_ok=True)
        indices = [0] + [int((4.25 + i*3)*fps) for i in range(6)]
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        tmp = args.output.with_suffix('.partial.mp4')
        proc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo',
            '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}', '-r', str(fps), '-i', '-',
            '-an', '-c:v', 'libx264', '-threads', '4', '-preset', 'fast', '-crf', '16',
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(tmp)], stdin=subprocess.PIPE)
        indices = range(frames)
    for i in indices:
        timeline.set_current_time(i/fps)
        app.update()
        rep.orchestrator.step(delta_time=0., rt_subframes=max(16, args.samples) if args.stills or not i else args.samples)
        frame = rgb.get_data()[:, :, :3].copy()
        if frame.shape != (size[1], size[0], 3) or frame.std() < 3:
            raise RuntimeError(f'Invalid frame {i}')
        if args.stills:
            Image.fromarray(frame).save(args.stills/f'{i:04d}.png')
        else:
            proc.stdin.write(frame.tobytes())
        if args.stills or i % fps == 0:
            print('Frame', i, 'of', frames, flush=True)
    if proc:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('FFmpeg failed')
        tmp.replace(args.output)
    rgb.detach([rp])
    rp.destroy()
finally:
    if proc and proc.poll() is None:
        proc.stdin.close()
        proc.wait()
    app.close()
