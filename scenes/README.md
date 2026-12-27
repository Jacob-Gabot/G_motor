# Record the six-motor tour

[OpenUSD stage](G_motor_showcase.usda) · [1080p video](../docs/media/G_motor.mp4) · [Comparison stage](S288_holdout.usda)

In Isaac Sim 6.3 open `G_motor_showcase.usda`, select **/World/Tour**, set the viewport to 16:9 and press **Play**. Enable timeline looping. For a locked wide shot select **/World/Overview**. Use RTX Real-Time for the lit materials and depth of field.

| Time in seconds | Shot |
| ---: | --- |
| 0–1.6 | Six fixed motors on a circular arc |
| 3.5–5.15 | S288 |
| 6.5–8.15 | M3508 P19 |
| 9.5–11.15 | GO-M8010-6 |
| 12.5–14.15 | GM6020 |
| 15.5–17.15 | M2006 P36 |
| 18.5–20.15 | Snail 2305 |
| 22.4–24 | Return to the opening view |

The camera travels between shots with an animated focus distance. The six outputs complete integer turns for seamless repetition. Speeds are chosen for visibility. They represent no control or load test. The housings are fixed above the rug, and the studio hides cables. The stage references the full NVIDIA SimReady rug, including its original mesh and three 4096 × 4096 maps.

## Headless capture

Run from the repository root in the Isaac Sim Python environment. Video encoding requires FFmpeg with libx264 on PATH. The default render includes 576 frames, omitting the duplicate loop endpoint.

```bash
python tools/record.py --stills renders/review --width 1280
python tools/record.py --output renders/G_motor.mp4
```

The default is silent 1920 × 1080 H.264 at 24 fps with eight RTX subframes. Use `--width 3840 --samples 16` for a larger, slower render. To adjust the arc or rotation counts, edit `MOTORS` in [showcase.py](../tools/showcase.py), then run `python tools/showcase.py` and `python tools/check_scenes.py`. The latter checks dependencies, framing, transforms and source texture resolution.

For a data-driven comparison open [S288_holdout.usda](S288_holdout.usda) and select `/World/Comparison`. See the [test protocol](../s288/README.md).

## Publish the README animation

The [looping preview](../docs/media/G_motor.gif) shows the group and six close-ups in 7.5 seconds. The [full video](../docs/media/G_motor.mp4) preserves the camera moves. Both feature the [Jacob_Ga](https://github.com/Jacob-Gabot) profile image and white titles. A [still image](../docs/media/cover.jpg) is also available.

Run `bash tools/brand.sh` after recording the default 1920 × 1080, 24 fps tour. The script uses FFmpeg with FreeType and libx264, Gifsicle with lossy compression, and TeX Gyre Heros Bold. Set `FONT_BOLD` to a compatible font file to override the Linux default. It writes the GIF and MP4 under `docs/media/` and keeps the unbranded capture in `renders/`.
