# Kezek: which plot to check first

A laptop app that shows how a small ML model, run on held-out aerial farm images, lets three
simulated drones reach crop-stress cells sooner than a row-by-row sweep, and keep working when a
drone or the ground link fails. Simulation only: nothing flies.

## Install (Python 3.11)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

| Command | What it does | Owner |
|---|---|---|
| `pytest -q` | 15 simulator tests | T1 |
| `python scripts/run_e1.py` | E1: sweep vs NDVI vs model over 20 fields, CSV + chart | T1 |
| `python scripts/run_e3.py` | E3: link loss and drone loss over 20 fields, CSV + chart | T1 |
| `python scripts/run_demo.py --seed 0 --scenario normal` | One demo run, printed; `--png` saves a snapshot | T1 |
| `streamlit run app/app.py` | The demo app | T3 |

Add `--fake` to any T1 script to use synthetic scores until `outputs/scores.csv` exists (T2, Wed).
Anything made from fake scores is named `_FAKE` and watermarked. It never goes in the deck.

Every assumption is in `config.yaml`, tagged measured, cited or assumption.
The dataset and model weights are never committed (see `.gitignore`).

T1 details: [`T1_PLAYBOOK.md`](T1_PLAYBOOK.md).
