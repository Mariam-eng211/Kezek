# App tour: every page, every control, and what to say

Start the app: `python -m streamlit run app/app.py` from the project folder (with `(.venv)` active). The browser
opens at http://localhost:8501. Close it with Ctrl + C in the PowerShell window.

## Top bar and the Field button

There is no sidebar. Every page has the Kezek logo and a menu bar at the top: the five main pages as
links, then **Proof** and **Build and business** as small menus. On a phone the bar folds into a menu
button.

| Control | Where | What it does | What to say |
|---|---|---|---|
| Top bar | Every page | Switches pages | - |
| **Field 7** button, then **Field** (0-99) | Top right of Mission control, Digital twin, Farmer dashboard | Builds a 12 x 12 field from 144 held-out test photos. Same number = same field. **7 = demo field** (closest to the median). The choice stays when you change page | "Each square is a real aerial photo the model never saw in training." |
| **Report language** | Inside the Field button on the Farmer dashboard (shows RU or EN) | Russian or English for the Farmer dashboard | - |
| Red "Demo data" label | Under the page title | Shown only when the real `scores.csv` is missing | If you see it, stop: the numbers are FAKE |
| Photos / hardware lines | Inside the Field button | Missing photos, hardware state when boards are connected | - |

## 1. Overview

A full-screen video of a Kezek drone hovering over a field, the line "Which plot to check first." and
one button, **See it in action**: it opens Mission control and starts *Run both* straight away (it stops
at 25%, as usual). The video is an 8-second loop rendered from our own 3D drone model, not a recording.
Below it: why Kezek (and what the name means), the three measured results, how it works, and links to
the main pages.

Scroll down for the measured numbers (read from `outputs/`, never typed): **E1 32% vs 23%**,
**E2 97% vs 37%** (precision of the top-20% picks), **E3 94% vs 54%**. Then "How it works" in four
steps, links to the main pages, and a line saying what is real and what is simulated.

Say: *"A cooperative manages dozens of small plots. Walking all of them takes days, so problems are
found late. Kezek decides which plot gets checked first."*

## 1b. How it works (the 3D film)

A 78-second 3D film of one mission with Kezek's own drones. The field and its scores are made up
(no dataset images), but the drones follow the same rule as the simulator. Chapters: **The field**,
**Look** (survey flight), **Score**, **Share** (the score map goes to every drone), **Claim and
check**, **Link lost** (the drones keep working), **Drone lost** (its plot is released after the
heartbeat timeout), **Report** (the Russian to-do list), **Inside the drone** (the camera zooms into
one drone: camera -> Kezek computer -> flight controller -> motors, plus GPS, mesh radio, telemetry
radio and battery). Controls: Play/Pause, a button per chapter, a scrub bar. Below the film: the
steps as a table, and where each piece of information travels (cable, MAVLink, mesh radio, telemetry
radio; the internet only to send the report).

Say: *"This is how our drone and our software work together: the drones decide among themselves,
keep going without the ground link, and the farmer gets a list."*

## 2. Mission control (the live demo)

| Control | What it does |
|---|---|
| **Scenario** | **Normal**: left = row sweep, right = Kezek. **Ground link lost**: left = central-only, right = hybrid; link drops at 40%. **Drone 2 lost**: both panels lose Drone 2. |
| **Drone 2 goes silent at (%)** | Only in *Drone 2 lost*: when the drone dies (default 40%). Hidden when hardware is on: then you unplug the board. |
| **Show AI priority layer** | Tints every plot by its AI score: sand (low) -> amber -> terracotta (check first) |
| **Pause at 25% of a full sweep** | Stops at the D25 moment. Keep it on |
| **Animation delay** | 0 = instant, 0.20 = slow. 0.05-0.08 looks good on a projector |
| **Run both** | Starts both missions from the beginning on the same field with the same three drones |
| **Continue** | Runs from the pause to the end |

On the maps: **terracotta ring** = stressed plot found; **green dot** = checked, healthy; **blue
triangle with a number** = drone, with a line to where it is heading; **grey triangle** = stopped or
lost; **red bar** = ground link lost. Above each map: method, "mission %", and "found / total".
Below: the **pause box** and the **event log** (e.g. "Drone 2 stopped responding", "Drone 2 lost;
the other drones share all remaining cells"). The expander "How to read this screen" lists what is
not modelled.

Say, at the pause (seed 7): *"Same three drones, same field, same time. The sweep found 20 of 86
stressed plots; Kezek found 27, a third more."* After link loss: *"Central-only stops and waits.
Our drones split the remaining plots among themselves and keep going."*

## 3. Digital twin

| Control | What it does |
|---|---|
| **Mission** | Normal, link lost (hybrid or central-only), or Drone 2 lost |
| **Inspect the twin at (%)** | Moves the twin and the tables to that moment |
| **Play / Pause and the 3D slider** | Animates the mission in 3D inside the browser |
| Drag with the mouse | Rotates; scroll zooms |
| **Inspect a plot** | Photo, AI score and rank, NDVI score, and, once checked, who checked it, when and what was found |

In 3D: the ground is coloured by state (terracotta = confirmed stress, green = healthy, amber = high
AI priority not yet checked, pale = low priority); diamonds = drones (lower while verifying, grey
when lost); square = ground station; blue lines = ground link; dotted green lines = drones sharing
claims. The table "Drones right now" shows each drone's plot, state (flying, verifying, choosing
next plot, holding, lost), target and plots done.

Say: *"This is a digital twin: a live copy of the field and the fleet. Watch the link drop: the blue
lines vanish, but the green drone-to-drone lines stay, and the work continues. Today the simulator
feeds it; on real drones, GPS telemetry would."* Switch to "central-only" to show drones parking.

## 3b. The drone

An interactive 3D model of what a Kezek inspection drone would carry. Drag to turn it; **Pause**
stops the slow turn. Click a number on the model, or a row in the list, to see what that part does:
flight controller, GPS, companion computer, camera (RGB + near-infrared gimbal and a multispectral
sensor on the belly), mesh radio, telemetry radio, battery, motors and propellers. Below: the parts
table, the cost estimate ($610-880, our own list) and how the drone would connect over MAVLink.

Say: *"This is our drone. We design and build our own drones and the software that runs on them.
Today it is a digital twin; we build the first ones after the hackathon."*

## 4. Farmer dashboard (where farmers see results)

| Control | What it does |
|---|---|
| **Drone flight time** | How long the drones flew before the report: 25% = a short morning flight; the last value = every plot checked |
| KPIs | Plots, checked, stress confirmed, likely stress not yet checked |
| **Map** | Every plot tinted: terracotta "!" = confirmed by a drone; amber = AI says check first; green = checked, healthy; pale = not checked |
| **Problems found** | Bar chart of confirmed problem types (drying out, weeds, nutrients, water) |
| **To-do list** (Top 5 / 10 / 20) | Confirmed problems first, then likely ones by AI priority, each with photo, priority, status, what was found and what to do |
| **Download table (CSV)** / **printable report** | Files the operator can print or send by messenger |

Language: the Field button (Русский / English). Say: *"This is what the agronomist opens on a
phone after the flight: a short list of plots to visit today, in Russian. The AI never diagnoses;
it decides the order of visits."* If asked where farmers see it: the operator hosts this page on
their laptop or server after each flight; no app to install; or prints the report.

## 5. Evidence

- **E1:** four numbers (Kezek 31.8%, sweep 23.4%, NDVI 16.8%, **perfect knowledge 37.2%**), the
  discovery-curve chart (median of 20 fields, band = middle half), and "How to read E1" with the two
  usual judge questions.
- **E2:** AUC, precision and recall in the top 20%, test images and fields, a table including a
  random-order reference row, the validation-vs-test check and the bootstrap interval.
- **E3:** bars for no event / link loss central-only / link loss hybrid / drone loss.
- **Reproduce:** the four commands that regenerate every number.

Say: *"Over 20 fields, not one lucky run. Kezek reaches 85% of what perfect knowledge would allow."*

## 6. The AI model

Pipeline diagram (photo -> 15 numbers -> gradient boosting -> score -> planner -> drones); the
training steps; the data-split table; the 15 features explained; a **ROC curve** and a **score
histogram** computed live from `scores.csv` (stressed plots pile up at high scores); the speed box
(reads `outputs/timing.txt`); and why we chose a small model.

Say: *"We split by farm field so the model can't memorise a farm, made every choice on validation,
and touched the test set once. We set a kill rule in advance: if the AI didn't beat NDVI, we'd drop
the AI claim. It passed."*

## 7. Hardware link

| Control | What it does |
|---|---|
| **Mode: Off** | Simulation only |
| **Virtual boards** | Pretend boards, for rehearsing: buttons **Unplug drone board 2**, **Plug back in**, **Press BOOT** |
| **ESP32 boards on USB** | Pick the port (usually "CP210x" or "CH340"), **Connect** / **Disconnect** |
| Live status | Ground board online, ground link up/cut, drone board alive and seconds since its last heartbeat, signal strength, event log; refreshes every second |

Say: *"These two ESP32s are a radio stand-in, not flight hardware. When I unplug this board, its
heartbeat stops, and the simulation loses Drone 2 at that exact moment."*

## 8. Business case

Tagged sliders (hectares, inspections, operator cost, Kezek fee) -> cost per hectare per season and
per cooperative, Kezek revenue per cooperative; the Agrodrone.kg price anchor (cited); a scale
scenario (cooperatives x hectares x fee); a competitor table; three reasons it can work; the
roadmap. Every input says **cited** or **assumption**.

## 9. Limits and sources

Real vs simulated table; "Never say / Say instead"; every assumption from `config.yaml` with its
tag; the data licence; the source list. Open it if a judge asks "what did you not test?".
