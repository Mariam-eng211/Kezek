# Business case, competitors and scaling

Every number is tagged **cited** (with source) or **assumption** (replace with interview answers).
The live calculator is the app's **Business case** page; the inputs are in `config.yaml` (`cost:`).

## Who uses it, who pays

| Role | Who | What they get |
|---|---|---|
| User | Cooperative's agronomist or field manager | A short, ranked to-do list after each flight (Farmer dashboard) |
| Operator | Drone service company (e.g. a spraying operator) | A new inspection service for drones they already own |
| Payer | The cooperative, per hectare per season (assumption) | Problems found sooner |
| Kezek | Software | Fee per hectare per season (assumption: 200 KGS) |

Cost to a cooperative = inspections per season x operator cost per hectare + Kezek fee.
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
| Drone makers and mapping software (DJI, Pix4Dfields, Sentera...) | Sell drones, sensors, whole-field maps | Answer "what does my field look like", not "which plot first, with several drones" | Ranking + coordination of several drones; works on existing drones |
| Agrodrone.kg | Spraying service | No inspection listed | Partner: Kezek gives them an inspection product |

Never claim "nobody else does this". Say: "We found no local service that offers this; we cannot
rule one out."

## Why it can work
1. **No hardware cost for farmers:** operators already own drones.
2. **Measured advantage:** a third more stressed plots found in the same flight time (E1).
3. **Robust:** the mission continues when the ground link drops (E3).
4. **Offline and private:** runs on a laptop; no cloud, no internet needed in the field.
5. **Local language:** reports in Russian (Kyrgyz after a native speaker checks it).

## Scaling plan

| Step | What | Proves |
|---|---|---|
| 1. Pilot (one season) | One operator, one cooperative. Collect local photos with agronomist labels | Stress found sooner on real plots; willingness to pay |
| 2. Retrain | Model on Kyrgyz crops; required anyway (the US dataset is research-only) | The AI works locally and is ours to sell |
| 3. Real drones | Companion computer + mesh radio; the planner runs on board | Coordination under real radio loss |
| 4. More operators | Software licence per operator; cooperatives pay per hectare | Repeatable sales |
| 5. Wider | Satellite pre-screening to choose which fields to fly; neighbouring Central Asian countries | Scale |

Illustration (assumptions, not a forecast): 20 cooperatives x 50 ha x 200 KGS = 200,000 KGS per
season. Use the app's scale sliders to show other cases.

## What we must not claim
Savings in water, money or yield (not measured); "farmers want this" without interview quotes;
"cheaper than competitors" (our BOM is an estimate, not quotes); "legal/approved" (not applied).

## Funding path
After the hackathon: more operator interviews -> pilot -> apply for funding (e.g. KEL Start, named
in our original plan).
