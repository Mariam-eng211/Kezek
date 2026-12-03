# Hero picture

`app/assets/hero.jpg` (the picture behind the Overview page) is made here. It is not a photo and
uses no dataset images:

1. `render.js` opens `drone_render.html` in headless Chromium and renders the drone from
   `app/assets/drone_model.js` (the same model as the 3D view on "The drone" page) on a transparent
   background, lit like a low evening sun.
2. `make_hero.py` paints the background with numpy (sky, mountain ridges, a patchwork of plots in
   perspective), blurs it like a shallow-focus photo, puts the drone on top and grades the frame.

```bash
node tools/hero/render.js drone_layer.png "w=2400&h=1350&ss=2&dist=13.6&tx=-1.0&ty=0.2&env=0.4&exp=0.82"
```

```bash
python tools/hero/make_hero.py drone_layer.png app/assets/hero.jpg
```

Dev only: needs Node with Playwright, and numpy, scipy and Pillow. The app only reads the JPG.
