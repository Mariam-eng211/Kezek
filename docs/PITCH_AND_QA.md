# Pitch, demo script and judge Q&A

Rule for every sentence: if a judge asks "did you measure that?" or "who told you that?", we have an
answer. Numbers are read off the screen from the final run, never memorised. If the final run on a
clean commit changes a number, update it here.

## 1. The pitch (about 5 minutes; cut to fit the organisers' slot)

The deck ("Kezek pitch deck") has 10 slides plus 2 backup Q&A slides. Speaker notes on every slide
repeat the lines below.

| Time | Slide | Speaker says |
|---|---|---|
| 0:00 | 1 Title | "Kezek means 'turn' or 'queue' in Kyrgyz. We decide which plot gets checked first." |
| 0:10 | 2 Problem | "About a million small family farms in Kyrgyzstan, 2.7 hectares on average (FAO). A cooperative manages many small plots. Walking them all takes days, so drying, weeds and nutrient problems are found late." + one interview quote |
| 0:35 | 3 How it works | "One aerial photo per plot. A small AI model ranks every plot. Drones check the most suspicious plots first, and coordinate among themselves." |
| 0:55 | 4 The drone | "This is our drone. We build the drone and its software. Today you see it as a digital twin." |
| 1:10 | 5 Live demo (switch to the app, 3 min, section 2) | The slide lists what to watch: 20 vs 27, 46 vs 82, 69 vs 74 |
| 4:10 | 6 Results | "Over 20 held-out fields: 32% vs 23% at a quarter of the mission. 97% of the AI's top picks are real problems." |
| 4:20 | 7 When things break | "When the link drops: 94% vs 54%. If a drone is lost, the others take over: 85%." |
| 4:30 | 8 Business | "Kezek owns and flies the drones. Cooperatives pay per hectare per season, and never buy a drone." |
| 4:45 | 9 Limits, scaling and ask | "Simulated drones, US data, no permits yet. Next: a pilot with one operator and one cooperative. We're looking for an operator, local images and a cooperative." |
| 4:58 | 10 Sources | Leave it up during questions |
| Q&A | 11-12 Backup | Show only if asked |

## 2. The 3-minute demo script (seed 7)

Setup before you walk on: app open on **Mission control**, field **7**, scenario **Normal**, AI
layer **on**, pause **on**, delay **0.05**, browser zoom 100%, 1920 x 1080. Hardware: either Off or
connected and tested (section 4 of `HACKATHON_PREP.md`).

| Time | Driver does | Speaker says |
|---|---|---|
| 0:00 | Points at the grid | "Each square is a real aerial photo our model never saw in training. Some hide dry patches, weeds or nutrient problems." |
| 0:15 | Toggles the AI layer off and on | "The model scores all 144 plots in [N ms from timing.txt] on this laptop. Darker means check first." |
| 0:30 | Presses **Run both** | "Same three drones, same field. Left flies row by row, like pilots do today. Right follows the AI." |
| 0:45 | Waits for the pause | "At a quarter of the mission time..." |
| 0:55 | Points at the counters | "...the sweep found **20** of 86 stressed plots. Kezek found **27**: a third more." |
| 1:05 | Scenario **Ground link lost**, **Run both**, **Continue** | "What if the ground station's radio drops? Left: drones that wait for orders. Right: ours." |
| 1:30 | Points at the red banner | "Central-only stops. Our drones split the remaining plots among themselves and keep going." |
| 1:45 | Scenario **Drone 2 lost**, **Run both** (or unplugs the ESP32 drone board) | "And if a drone is lost, its heartbeat stops and the others take over. No plot is skipped." |
| 2:00 | Opens **Digital twin**, presses **Play** | "This is the digital twin: field, drones and radio links. Green dotted lines are drones talking to each other." |
| 2:20 | Opens **Evidence** | "Over 20 fields, not one lucky run: 32% vs 23%. The model beats the NDVI formula, AUC 0.84 vs 0.43." |
| 2:40 | Opens **Farmer dashboard** (Русский) | "This is what the agronomist gets: a to-do list in Russian, with the photo and what to check." |
| 2:55 | Back to slides | "Tested in simulation on public data. Next: a pilot on local fields." |

If the app does not respond within 10 seconds or shows an error: say "Here is the recording of the
same run" and play the backup video.

## 3. Hard questions and answers

### The AI
1. **What AI do you use?** A gradient-boosting classifier (scikit-learn HistGradientBoosting) on 15
   numbers per photo: colour, near-infrared, NDVI statistics and texture. It outputs a 0-1 priority.
2. **Why not deep learning?** It would need a GPU and much more data and time. A small model runs
   on any laptop in milliseconds, its inputs are interpretable, and it already reaches 97% precision
   in its top picks. A pretrained CNN is our next experiment, not a requirement.
3. **How did you train it?** 4,285 training photos from 355 fields; settings chosen on 1,960
   validation photos from other fields; tested once on 1,729 photos from 124 fields it never saw.
4. **How do you know it isn't leaking?** We split by field, never by photo. Validation AUC 0.835 vs
   test 0.836: if it leaked, test would be suspiciously higher. Our leakage alarms (test above 0.95,
   test far above validation) did not fire.
5. **Is 0.84 good?** It is the probability that a random stressed plot outranks a random healthy one.
   What matters for us is the top of the list: 97% of the top 20% are truly stressed, against 61% at
   random.
6. **Why is NDVI worse than random?** We chose its direction on validation, where it worked a bit
   (0.58). On new farms it reversed (0.43). Greenness alone does not transfer between farms. That
   is the case for a trained model.
7. **What accuracy?** We don't quote accuracy: 61% of plots are stressed, so "always stressed" would
   be 61% accurate and useless. We quote AUC and top-20% precision and recall.
8. **What does "stressed" mean?** Drying out, nutrient deficiency, weed cluster or standing water
   covering at least 5% of the photo, from hand-labelled masks. It is broad (61% of photos), so the
   value is in ranking, not in a yes/no.
9. **Does it work in Kyrgyzstan?** Not tested. Trained on US farms. Local validation is the pilot,
   and the commercial model must be retrained on local images anyway (licence).
10. **How fast is it?** [N] ms per plot on this laptop's CPU, model [S] KB (`timing.txt`). We have
    not run it on drone hardware.

### The simulation and coordination
11. **Is this real flight?** No. Simulated drones on a grid. We did not model flight physics,
    wind, batteries or radio range; that's why time is "% of a sweep", not minutes.
12. **Isn't the row sweep a straw man?** It is what a pilot flies today, with the same three drones
    split into three equal pieces. We also compare against NDVI order, which uses our same planner.
13. **Why does Kezek take longer to finish everything?** It jumps to urgent plots first; covering
    every plot takes about 130% of a sweep. The point is finding problems early.
14. **Is 32% good if the sweep gets 23%?** The best possible with perfect knowledge is 37%.
    We reach about 85% of the ceiling.
15. **Is it decentralised / a swarm?** We say: three simulated drones that share work when the
    ground link drops. Each drone runs the same rule and shares claims; no drone is in charge.
16. **What if drones can't hear each other?** In the sim they always can. That is a stated
    assumption. Real systems need a mesh radio; our ESP32 boards show the heartbeat part.
17. **Is it optimal?** No claim. It beats the two baselines we tested. A full auction (CBBA) is a
    possible upgrade; ours is a simple greedy rule inspired by it.
18. **What if the model is wrong?** Every plot is still visited eventually (tested). Bad scores
    only change the order. Fallbacks: NDVI order, then a plain sweep (one line in `config.yaml`).

### Hardware and real drones
19. **How does the app connect to drones?** Today: the ESP32 ground board on USB sends JSON lines to
    the app. In a real system: each drone has a flight controller (Pixhawk + ArduPilot) and a
    companion computer running our planner; the app talks to drones over MAVLink telemetry through
    the same interface (`BaseLink`).
20. **What do the ESP32s do?** A real radio heartbeat between two boards (ESP-NOW). Unplug the
    drone board: Drone 2 is lost in the simulation at that moment. They are not flight hardware.
21. **What would a drone cost?** Our own parts estimate is $610-880 per drone (our BOM, not quotes).
    Kezek pays for the drones; the per-hectare fee pays them back over several seasons.
21a. **Did you build the drone?** Not yet. We designed it (3D model, parts list) and built the
    software and the radio stand-in. This demo is its digital twin; the first drones come after the
    hackathon, paid for by a grant and a paid pilot season.

### Business
22. **Who pays?** Cooperatives pay per hectare per season; Kezek's own drones and a certified pilot
    fly the inspections. Later, operators buy or lease Kezek drones and pay a software licence. This is
    our assumption until interviews confirm it ([k] of [n] said...).
23. **Competitors?** Free satellite maps (coarse for 2-3 ha plots, clouds), walking the fields, drone
    makers and mapping software (they sell hardware and maps). Agrodrone.kg sprays (1,200 KGS/ha)
    and lists no inspection: a partner. We found no local service that does this; we can't rule
    one out.
24. **How much does it save?** We have not measured savings. Finding stress sooner is how savings
    would happen; the pilot measures it.
25. **How do you scale?** First Kezek drones -> pilot with one cooperative -> retrain on local data
    -> more cooperatives, drones sold or leased to operators, satellite pre-screening -> neighbouring
    countries.
26. **Is it legal?** Real flights need registered drones, certified operators and flight approval
    (draft civil aviation rules, Dec 2025 / Apr 2026). We register our drones and fly with certified
    pilots: our own, or a licensed partner's.
27. **Data privacy?** Everything runs offline on the operator's laptop; no cloud. Photos stay with
    the cooperative.
28. **Why is it better than existing solutions?** It answers a different question: not "what does my
    field look like" but "which of my many small plots should I check first, with the drones I
    have". Measured: a third more stressed plots in the same time.

### Honesty checks
29. **Did you write code before the event?** [Use the organisers' answer.] Everything pre-existing
    is declared in the repo history.
30. **Can we see the code?** Yes, the repo has the code, tests (`python -m pytest`) and scripts that
    regenerate every number. Data and model are not public: research-only licence.
31. **What's the weakest part?** The simulator's perfect radio and the US training data. Both are
    exactly what the pilot tests.
