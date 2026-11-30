# External ledger: liber-primus-bench (2026-11-16 → 2026-11-30)

**Contributed as an external ledger, not as a campaign of this repo.** Nothing here was pre-registered under this repo's PREREG rule, and none of it went through `core/`. Everything should be read as **RETROACTIVE** and reviewed the same way as the F18(ii) cross-ledger audit. Nothing is decrypted.

The material is an independent GPU bench (single RTX 4060) run over the 12,956 unsolved runes (LP pages 0–55, our numbering). It took about 190 GPU-hours. Every verdict has:
- a **positive control**: a planted ciphertext that must be recovered at the right offset and form;
- a **null control**: random or shuffled windows that set the noise floor.

The bench first reproduces the 9 solved sections exactly by re-encoding (`bench/verify_solved.py`). Third-party repositories were read as data only; their code was never executed.

Reports are in French (`docs/`). This page is the English summary.

## Why it may be useful here

MAP.md lists **external literary keytexts (L4)** as a disclosed gap of the Track C close. That is, running keys from texts outside the book, beyond the ~200 thematic keytexts. This ledger covers that gap at large scale. It only covers it under its own statistic (see caveats).

## Results

| # | Hypothesis | Coverage | Controls | Verdict | Report |
|---|---|---|---|---|---|
| 1 | Running key = English book (Project Gutenberg) | ~61,800 books (lots 1–3), later 77,581. Continuous key, chained per section, non-chained z29, decimated s = 2..10. Several transliterations (gp / letters) and both directions | Plants recovered | **NEGATIVE** | docs/REPORT.md … REPORT5.md, REPORT7_livres.md |
| 2 | Running key from Cicada 2012–2016 artefacts and from number sequences (OEIS, primes, totients …) | 204 artefact files, full archive (1,122 files), 54+ sequences | Plants recovered | **NEGATIVE** | REPORT7_art*.md, REPORT7_seq.md, REPORT7.md |
| 3 | **DJU BEI anchor.** The only 6-rune repeat (positions 6555 and 12950, separation 6395) is read as the same plaintext under the same key segment. A book key must then contain a 6-gram repeated at gap Δ; three 60-rune windows are decrypted locally under 116 forms p = ±c ± k + s | 77,581 books × 2 transliterations × 2 directions. Δ ∈ [5000, 6600], then Δ ∈ [3000, 9000]. Also sequences and Cicada files | 30/30 plants recovered exactly (score ≈ 110); noise ≤ 3 | **NEGATIVE** (best 2.8) | docs/CHANTIER.md (27/11–30/11), results/djubei*.log |
| 4 | Hidden alphabet σ + free affine map per word + key by real position, c = σ(a_w(p + k_j) + b_w). Mixture likelihood with nulls, simulated annealing on GPU, all 841 (k1, k2) keys, both plaintext spellings (runic / letter-by-letter) | 49,152 (R) and 16,384 (L) chains per key | Planted key ranked first (287 vs median −180) | **Family excluded**, within measured search power (~1e-4 success per chain for R) | REPORT10.md, CHANTIER.md |
| 4b | Same as 4, with at most one null per word | 24,576 chains per key | **Planted controls weak**: 1 of 2 recovered, by a narrow margin | Indicative only, **not** an exclusion | CHANTIER.md |
| 5 | Mechanism of the T relation (T(x) = 24 − 2x mod 29 at lag 6 inside words) and the anti-doublet rule: "torsion" (6 alphabets per word) vs "repair" (pnotisdev R3/R4), ABC with a pre-registered Bayes factor > 10 rule | 7 models × 20,000 replicates on the real layout, 14 statistics | Replicate recognition 52–100 % | **Undecided** (best model M5 vs M7 BF 2.4). But: any mechanism must also produce a **lag-5 echo** (104 observed vs 72 expected). R3 is excluded for letter-by-letter spelling. Nulls are not required for letter-by-letter spelling | REPORT9.md, REPORT11.md |
| 6 | "Word space counts as a position". Predicted cells announced before computing | 5 models × 5,000 replicates | Positive control detected 100/100 | **NEGATIVE** (sum z −0.4, P 0.58) | REPORT11.md |
| 7 | Deep-web hash page: an archived copy of the onion page whose hash is given in the solved text | Common Crawl (99,963 distinct contents), Wayback (all tor2web gateways 2013–2014, 10,572 pages), archive.today. Hashes: SHA-512, SHA3-512, BLAKE2b, Whirlpool, plus gateway-rewrite and newline variants | Planted gateway-rewritten page recovered | **No match** | docs/RAPPORT_P56.md |

## Caveats, relevant to this repo's doctrine

- **English-side scoring.** Most scans use runic English quadgrams. That is exactly the English-only-negative failure mode this README warns about. Results 1–3 are negatives *for English plaintext* only.
- **Known artefact, disclosed.** Scan 3 on Cicada files once gave 108.8. The key was the Liber Primus ciphertext itself (FlareZ123 `lp2-corpus.json`), so the decrypt was a constant run ("OOOO…"), which the quadgram model rewards. This is a self-pair artefact of the same class as this repo's #6 cyclic flag.
- **No MC null of the max per family.** Thresholds came from separate null runs and planted controls, not from re-running each full sweep on shuffled targets.
- **Search power.** For result 4, exclusion holds within the measured success probability per chain, not exhaustively.

## Layout

- `bench/`: all code (Python, NumPy, CuPy, raw CUDA kernels).
- `docs/`: reports, one per campaign, in French.
- `results/`: logs and JSON summaries. Files over 2 MB are excluded.
- `README_FR.md`: the original French README.

Reproducing requires the third-party clones listed in `README_FR.md`, the Gutenberg corpus (`bench/fetch_corpora.py`) and an NVIDIA GPU. Licence: MIT (code).
