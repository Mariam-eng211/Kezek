# Dataset terms: Agriculture-Vision (summary)

**Official text:** `Agriculture-Vision Dataset Terms of Use.pdf`, inside the same S3 folder as the data
(`s3://intelinair-data-releases/agriculture-vision/cvpr_paper_2020/`). `scripts/download_data.sh`
saves it to `data/Terms_of_Use.pdf`. This page summarises it in our own words; the PDF is what
binds us. Read on Dec 2, 2026. Not legal advice.

Parties: IntelinAir, Inc. and whoever downloads the data. Downloading or using it means you accept.

## What it allows
- A non-exclusive, revocable, royalty-free licence **only to develop non-commercial research
  applications**.
- Sharing with research colleagues who also accept the terms (e.g. teammates).

## What it forbids
- **Any commercial use** of the dataset or anything derived from it, including building or linking
  it to a commercial product or service.
- Selling, licensing or redistributing the data.
- **Posting the dataset anywhere public:** code repos, websites, blogs, social media.
- Derivative works beyond non-commercial research.
- Getting the data from any source other than the official link.

## Other terms
- Papers about the data must cite the Agriculture-Vision paper (Chiu et al., CVPR 2020).
- IntelinAir can end the licence at once for a violation; then every copy must be deleted.
- No warranty; California law; liability capped at $500.
- Contact: support@intelinair.com

## What this means for Kezek (answer to open question 2)
| Question | Answer | What we do |
|---|---|---|
| Use it for a hackathon demo? | Yes, as a non-commercial student research prototype. | Say so on the limits slide. |
| Keep it in the repo? | No. | `data/` and `outputs/` stay in `.gitignore`; repo stays **private**. |
| Show images on stage? | Not addressed directly. A few thumbnails in a live demo is low risk; posting them online is not allowed. | Show in the app only. No images in the deck if it gets uploaded, no images in a public video. |
| Share model weights? | Not addressed; a model may count as "derived from" the data. | Don't publish `model.joblib`. Ask support@intelinair.com if needed. |
| Sell Kezek with this model? | **No.** Commercial use is forbidden. | Pitch: the commercial version is retrained on local Kyrgyz imagery collected in the pilot. |
| Submit the repo to organizers? | Code yes, data no. | Submit code only; if the repo must be public, check that no images/thumbnails/model files are in it. |
