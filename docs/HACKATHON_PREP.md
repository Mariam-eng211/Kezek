# Hackathon preparation guide (Dec 3-6, 2026)

Paths are for the demo laptop: `C:\Users\ACER\Desktop\decentralized_drone_swarms\Kezek\Kezek-sim`.
Run every command in PowerShell inside that folder, with `(.venv)` showing.

## Thursday Dec 3 (today): get everything onto the demo laptop

**1. Get the new code**
```
git switch main
git pull
pip install -r requirements.txt
python -m pytest -q
```
Expect **all tests passed**. `pip install` adds plotly, scikit-learn and pyserial.

**2. Copy T2's files into `outputs\`** (USB stick or the `outputs-T2` folder you unzipped):
`scores.csv`, `scores_detail.csv`, the whole `thumbs` folder, `e2_*.csv`, `e2_report_*.md`,
and `timing.txt` once T2 has measured it.

**3. Check the app:** `streamlit run app/app.py`. No red "Demo data" label under the page
titles, and no "Photos: 0/144" line inside the Field button (photos found). Click through all 9 pages.

**4. T2, today:** on T2's laptop, inside an up-to-date clone of the repo (so files are tagged with the
commit), with the dataset in `data/av2017`:
```
python scripts/make_scores.py --data data/av2017
python scripts/time_model.py --data data/av2017
```
Send the new `outputs\e2_<commit>.csv`, `e2_report_<commit>.md`, `scores.csv`, `scores_detail.csv`
and `timing.txt`. Write the ms and KB numbers into `docs/MODEL_CARD.md`.

**5. Offline backup:**
```
pip download -r requirements.txt -d wheels
```
Copy `wheels\` and `outputs\` to the USB stick. Offline install: `pip install --no-index --find-links wheels -r requirements.txt`.

**6. Biz:** interviews (target 5: at least 1 operator, 1 cooperative or agronomist), real cost
numbers into `config.yaml` (`cost:` section, change the tag to `cited`), deck numbers from this repo.

## Friday Dec 4: freeze, record, rehearse

**15:00-17:00: bug fixes only.** Fresh install on a second laptop (README steps). **17:00 = feature
freeze**: nothing new after this. Anything not working at 17:00 is hidden from the demo, not fixed.

**17:00-19:00: final numbers on a clean commit**
```
git status            # must say: nothing to commit, working tree clean
python scripts/run_e1.py
python scripts/run_e1.py --set kezek_scorer=ndvi
python scripts/run_e3.py
```
New file names must have **no** `-dirty` and **no** `_FAKE`. Check the Evidence page shows them.
Confirm seed 7 still pauses at about 20 vs 27 (`python scripts/run_demo.py --seed 7 --scenario normal`).
Copy the final numbers into the deck and `docs/PITCH_AND_QA.md`.

**Then record the backup video (T3), section below.**

**19:30-21:30: rehearse 3 times with a timer.** One person drives, one speaks. Then the Q&A drill:
someone reads questions from `PITCH_AND_QA.md`, the speaker answers in under 20 seconds.

**21:30: pack** (list below). Sleep.

## How to film the backup demo video

Goal: a 2:15 silent screen recording of the demo (Plan v2, section 7), MP4, 1920 x 1080.
Licence rule: **do not upload it publicly** (it shows dataset photos). Keep it on laptops, USB, phone.

1. Install **OBS Studio** (obsproject.com). First start: choose "Optimize for recording".
2. In OBS: **Sources -> + -> Display Capture -> OK**. Settings -> Output -> Recording format **mp4**;
   Settings -> Video -> Base and Output resolution **1920x1080**.
3. Add the honesty caption: **Sources -> + -> Text (GDI+)**, text:
   `Recorded Dec 4, commit <hash>, field 7`. Drag it to a corner. (`git log -1 --format=%h` gives the hash.)
4. Prepare the app: Mission control, field 7, scenario Normal, AI layer on, pause on, delay **0.08**,
   browser full screen (F11), zoom 100%, close other tabs and notifications.
5. Press **Start Recording** in OBS, then follow this, without talking:

| Video time | Do this | Must be visible |
|---|---|---|
| 0:00-0:13 | Hover over the grid | Photos of the field (held-out test images) |
| 0:13-0:28 | Toggle **Show AI priority layer** off, then on | The overlay appearing; open The AI model page's speed box briefly if timing is measured |
| 0:28-0:58 | **Run both**, wait for the pause | Both counters readable at 25% (20/86 vs 27/86) |
| 0:58-1:38 | Scenario **Ground link lost** -> **Run both** -> **Continue** | Red banner, central-only drones holding, hybrid continuing |
| 1:38-1:53 | Scenario **Drone 2 lost** -> **Run both** -> **Continue** | Grey drone, event-log line "Drone 2 lost..." |
| 1:53-2:13 | Open **Evidence** and scroll slowly | E1 chart and numbers, E2 table |
| 2:13-2:15 | Open **Farmer dashboard** (Русский) | The to-do list |

6. **Stop Recording**. The file is in Videos. Watch it once full screen.
7. Copy to: both laptops' desktops, the USB stick, a phone.
8. Rehearse the switch twice: "Here is the recording of the same run", then play.

## Saturday Dec 5 and Sunday Dec 6 (event)

- **Sat morning:** test the projector (HDMI / USB-C adapter), resolution 1920 x 1080 and 1280 x 720,
  browser zoom. Run the full demo once on the venue setup. Ask a mentor to attack E2 and the
  business case.
- **Sat afternoon:** fixes from mentor feedback only. **No new features after 12:00.**
- **Sat evening:** 2 rehearsals including switching to the backup video.
- **Sun:** 2 rehearsals in the morning; equipment check 1 hour before; pitch.

## Day-of checklist (1 hour before)

- [ ] Laptop charged + charger; phone hotspot ready (top-up done)
- [ ] App running, field 7, Mission control, scenario Normal, delay 0.05, pause on
- [ ] No FAKE warning; photos visible
- [ ] Wi-Fi **off** test: the app still works
- [ ] Hardware (if used): boards flashed, power bank charged, Hardware page shows "alive";
      rehearsed unplug once. If anything is flaky: Mode **Off** and do the slider version
- [ ] Backup video on the desktop, opened in a player, paused at 0:00
- [ ] Slides open on slide 1
- [ ] Notifications off (Windows Focus), screen saver off

## Packing list

HDMI and USB-C adapters · laptop chargers · USB stick (video, wheels, outputs) · power bank for the
ESP32 drone board · both ESP32 boards + 2 USB data cables · printed Q&A sheet and one-page summary ·
phone with the video · extension cord.

## Roles on stage

| Person | Job |
|---|---|
| Biz | Speaks the pitch and the demo script; owns business questions |
| T3 | Drives the laptop; switches to the video if needed |
| T1 | Answers simulation, coordination and hardware questions |
| T2 | Answers model, data and licence questions |
