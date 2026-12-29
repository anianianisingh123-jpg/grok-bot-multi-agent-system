# Data Provenance Protocol

When an agent pulls economic or financial series from public agencies, small silent errors—overwriting a raw file, averaging two conflicting sources, or splicing across a statistical redefinition—can corrupt an entire thesis. Every research desk follows this provenance standard.

---

## 1. Raw Files Stay Immutable

Any file downloaded from a primary publisher (central bank, treasury department, statistical agency, or SEC filing) lands in a read-only `Data/raw/` folder.

- Never edit, overwrite, or re-save a raw file.
- Copy the file into `Data/clean/` and perform all transformations on the copy.

---

## 2. Log Every Cleaning Step

Every cleaned dataset gets a companion provenance log alongside it (for example, `m2.csv` gets `m2-provenance.md`). Each log records:

- Raw filename and location.
- Publisher and exact source endpoint or release.
- Date of the pull.
- Every cleaning or transformation step in order, and what changed.
- Any known series breaks or methodology changes.
- The second primary source used to verify key figures, and whether both agreed.
- Any disagreements (with both values preserved) and any `UNVERIFIED` flags.

---

## 3. Keep Series Breaks Visible

Statistical agencies periodically change how a series is constructed—such as the 2020 M2 monetary aggregate redefinition or changes in Consumer Price Index methodology.

- Record the break date, what changed, and which stretch uses which definition in the provenance log.
- Mark the break explicitly on any chart and note it in the caption.
- Never splice two different definitions into one continuous line silently.

---

## 4. Primary Sources First & Two-Source Cross-Checks

Key figures must come from the primary release—an official statistical table, central-bank release, treasury auction result, or regulatory filing. News articles can point toward a release, not substitute for it.

- Cross-check load-bearing figures against a second primary source whenever available.
- When two sources disagree, **keep both figures** and flag the discrepancy in the provenance log and caption. Never average them or quietly drop the inconvenient number.

---

## 5. Label Estimates, Scenarios, and Gaps

- **`ESTIMATE`:** Any number that is calculated, interpolated, or constructed rather than directly published is tagged as an estimate with its method stated.
- **Scenarios, not forecasts:** Deterministic model runs (such as long-horizon debt projections) are always labeled as scenarios under stated assumptions—never forecasts.
- **`UNVERIFIED`:** Any figure that cannot be confirmed against a primary source carries an `UNVERIFIED` tag across every table, caption, and memo that references it, and is listed explicitly under Data Gaps.
