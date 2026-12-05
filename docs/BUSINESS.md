# Business case, competitors and scaling

Every number is tagged **cited** (with source) or **assumption** (replace with interview answers).
The live calculator is the app's **Business case** page; the inputs are in `config.yaml` (`cost:`).

## Who uses it, who pays

| Role | Who | What they get |
|---|---|---|
| User | Cooperative's agronomist or field manager | A short, ranked to-do list after each flight (Farmer dashboard) |
| Kezek | Builds and owns the drones, writes the software, flies with a certified pilot | Fee per hectare per season for drones + software (assumption: 200 KGS) |
| Payer | The cooperative, per hectare per season (assumption) | Problems found sooner, no drone to buy |
| Operator (later) | Drone service company (e.g. a spraying operator) | Buys or leases Kezek drones and pays a software licence |

At this hackathon the drones are a digital twin: a 3D design, a parts list ($610-880 per drone, our
estimate, not quotes) and simulated flights. We build the first drones after it.

## How Kezek makes money
1. **Inspection service (first):** Kezek's drones and a certified pilot fly the plots; the
   cooperative pays per hectare per season.
2. **Drones + licence (later):** operators buy or lease Kezek drones and pay a yearly software licence.
3. **Money to build the first drones:** a start-up grant (e.g. KEL Start), one paid pilot season,
   letters of intent from cooperatives. A plan, not money we have.

Cost to a cooperative = inspections per season x flight cost per hectare + Kezek fee.
With today's assumptions (4 inspections x 300 KGS + 200 KGS) = **1,400 KGS per hectare per season**.
Price anchor (cited): Agrodrone.kg charges **1,200 KGS/ha for spraying only** and lists no
inspection service (FAO AgriTech Observatory).

## Market context (cited)
- About **1 million small family farms**, about **2.7 ha** average (FAO Family Farming Knowledge
  Platform). Individual farms produced 97% of agricultural output (FAO, 2007).
- Digital Farmer 2025 forum, Bishkek: the agriculture minister said drones with AI can find weeds
  and weaker crops (Kaktus.media). Government interest, not a competitor.
- Regulation: draft rules (Dec 2025, Apr 2026) require drone registration, an operator certificate
  and flight approval at least 3 days ahead (24.kg, Economist.kg). Temporary bans happened around
  summits in 2026.

## Alternatives and why Kezek is different

| Alternative | What it does | Its gap | Kezek |
|---|---|---|---|
| Walking every plot | Agronomist visits plots one by one | Takes days; problems found late | Visits the most suspicious plots first |
| Free satellite greenness (NDVI) maps | Maps every few days, about 10 m pixels | Coarse for small plots, clouds; on our test fields greenness ranked worse than random | A trained model on aerial photos; AUC 0.84 vs 0.43 |
| Drone makers and mapping software (DJI, Pix4Dfields, Sentera...) | Sell drones, sensors, whole-field maps | Answer "what does my field look like", not "which plot first, with several drones" | Our own drones built for one job: ranking + coordination of several drones |
| Agrodrone.kg | Spraying service | No inspection listed | Partner: could lease Kezek drones for an inspection product |

Never claim "nobody else does this". Say: "We found no local service that offers this; we cannot
rule one out."

## Why it can work
1. **No drone to buy for farmers:** Kezek owns and flies the drones; cooperatives pay per hectare.
2. **Measured advantage:** a third more stressed plots found in the same flight time (E1).
3. **Robust:** the mission continues when the ground link drops (E3).
4. **Offline and private:** runs on a laptop; no cloud, no internet needed in the field.
5. **Local language:** reports in Russian (Kyrgyz after a native speaker checks it).

## Scaling plan

| Step | What | Proves |
|---|---|---|
| 1. First drones | Build two or three Kezek drones from our parts list; the planner runs on board | Coordination under real radio loss |
| 2. Pilot (one season) | One cooperative, Kezek drones, a certified pilot. Collect local photos with agronomist labels | Stress found sooner on real plots; willingness to pay |
| 3. Retrain | Model on Kyrgyz crops; required anyway (the US dataset is research-only) | The AI works locally and is ours to sell |
| 4. More customers | More cooperatives; drones sold or leased to operators with a software licence | Repeatable sales |
| 5. Wider | Satellite pre-screening to choose which fields to fly; neighbouring Central Asian countries | Scale |

Illustration (assumptions, not a forecast): 20 cooperatives x 50 ha x 200 KGS = 200,000 KGS per
season. Use the app's scale sliders to show other cases.

## What we must not claim
Savings in water, money or yield (not measured); "farmers want this" without interview quotes;
"cheaper than competitors" (our BOM is an estimate, not quotes); "legal/approved" (not applied);
"we built our drone" (it is designed; the demo is its digital twin).

## Funding path
After the hackathon: more operator interviews -> pilot -> apply for funding (e.g. KEL Start, named
in our original plan).
