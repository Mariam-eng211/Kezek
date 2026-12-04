# Hero video

`app/static/hero.mp4` (the drone hovering behind the Overview page) and its first frame
`app/static/hero.jpg` (shown while the video loads, and to visitors who ask for less motion) are made
here. They are not recordings and use no dataset images:

1. `render.js` opens `drone_render.html` in headless Chromium and renders the drone from
   `app/assets/drone_model.js` (the same model as the 3D view on "The drone" page) on a transparent
   background, lit like a low evening sun. With `--frames 192` it renders an 8-second hover loop:
   a slow drift and bob, and blurred spinning blades, all repeating exactly so the loop has no seam.
2. `make_hero.py` paints the background with numpy (sky, mountain ridges, a patchwork of plots in
   perspective), blurs it like a shallow-focus photo, puts each drone frame on top, grades it, and
   encodes the frames with ffmpeg.

```bash
node tools/hero/render.js frames "w=2400&h=1350&ss=1.6&dist=13.6&tx=-1.0&ty=0.2&env=0.4&exp=0.82" --frames 192
```

```bash
python tools/hero/make_hero.py --video frames app/static/hero.mp4
```

```bash
python tools/hero/make_hero.py frames/f0000.png app/static/hero.jpg
```

Dev only: needs Node with Playwright, numpy, scipy, Pillow and ffmpeg. The app only reads the files.
Delete the `frames` folder afterwards (about 190 PNG files).
