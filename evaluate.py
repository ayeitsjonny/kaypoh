"""
Kaypoh evaluation script
------------------------
Runs every message in a labelled test set through Kaypoh's analysis and
reports real numbers you can put in your pitch and Devpost write-up.

Usage:
    python evaluate.py test_set.csv                 # run Kaypoh (edit classify() first)
    python evaluate.py test_set.csv --baseline      # run a simple keyword filter instead
    python evaluate.py test_set.csv --compare       # run both, side by side

test_set.csv needs three columns:
    id,text,label
    label is either "scam" or "legit"

Outputs:
    - metrics printed to the terminal
    - results_<mode>.csv with every message, its label, Kaypoh's verdict and whether it was right
"""

import argparse
import csv
import sys
import time

# Verdicts that count as "Kaypoh flagged this message".
# If your bot returns e.g. "high" / "medium" / "low", change these sets.
FLAGGED = {"scam", "suspicious", "high", "medium"}
NOT_FLAGGED = {"safe", "legit", "low"}


# ---------------------------------------------------------------------------
# 1. EDIT THIS: connect to your bot's real analysis function
# ---------------------------------------------------------------------------
def classify(text: str) -> str:
    """
    Return Kaypoh's verdict for one message as a lowercase string,
    e.g. "scam", "suspicious" or "safe".

    Replace the body with a call to the same function your Telegram bot uses,
    so you are testing exactly what users get. For example:

        from bot.analyser import analyse_message
        result = analyse_message(text)
        return result["verdict"].lower()
    """
    raise NotImplementedError(
        "Edit classify() in evaluate.py to call your bot's analysis function."
    )


# ---------------------------------------------------------------------------
# 2. Keyword baseline (for comparison: shows what the AI adds)
# ---------------------------------------------------------------------------
SCAM_KEYWORDS = [
    "urgent", "immediately", "verify your account", "suspended", "click here",
    "transfer", "gift card", "won", "prize", "lucky draw", "police", "mas officer",
    "your parcel", "customs", "refund", "investment", "guaranteed returns",
    "otp", "password", "bank account", "limited time",
]


def baseline_classify(text: str) -> str:
    t = text.lower()
    return "scam" if any(k in t for k in SCAM_KEYWORDS) else "safe"


# ---------------------------------------------------------------------------
# Evaluation logic (no need to edit below)
# ---------------------------------------------------------------------------
def load_test_set(path: str):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = {"id", "text", "label"} - set(reader.fieldnames or [])
        if missing:
            sys.exit(f"Test set is missing column(s): {', '.join(sorted(missing))}")
        for line_no, row in enumerate(reader, start=2):
            label = row["label"].strip().lower()
            if label not in {"scam", "legit"}:
                sys.exit(f"Line {line_no}: label must be 'scam' or 'legit', got '{row['label']}'")
            if not row["text"].strip():
                sys.exit(f"Line {line_no}: text is empty")
            rows.append({"id": row["id"].strip(), "text": row["text"], "label": label})
    if not rows:
        sys.exit("Test set is empty.")
    return rows


def is_flagged(verdict: str) -> bool:
    v = verdict.strip().lower()
    if v in FLAGGED:
        return True
    if v in NOT_FLAGGED:
        return False
    raise ValueError(
        f"Unknown verdict '{verdict}'. Add it to FLAGGED or NOT_FLAGGED at the top of the script."
    )


def run(rows, classifier, mode_name):
    results = []
    errors = 0
    for i, row in enumerate(rows, start=1):
        try:
            verdict = classifier(row["text"])
            flagged = is_flagged(verdict)
        except NotImplementedError:
            raise
        except Exception as e:  # API errors, timeouts, unknown verdicts
            print(f"  [{row['id']}] error: {e}", file=sys.stderr)
            verdict, flagged = f"ERROR: {e}", None
            errors += 1
        results.append({**row, "verdict": verdict, "flagged": flagged})
        print(f"  {mode_name}: {i}/{len(rows)}", end="\r")
    print(" " * 40, end="\r")
    return results, errors


def metrics(results):
    scored = [r for r in results if r["flagged"] is not None]
    tp = sum(1 for r in scored if r["label"] == "scam" and r["flagged"])
    fn = sum(1 for r in scored if r["label"] == "scam" and not r["flagged"])
    fp = sum(1 for r in scored if r["label"] == "legit" and r["flagged"])
    tn = sum(1 for r in scored if r["label"] == "legit" and not r["flagged"])
    n = tp + fn + fp + tn
    return {
        "n": n, "tp": tp, "fn": fn, "fp": fp, "tn": tn,
        "accuracy": (tp + tn) / n if n else 0.0,
        "scams_caught": tp / (tp + fn) if (tp + fn) else 0.0,      # recall
        "false_alarms": fp / (fp + tn) if (fp + tn) else 0.0,      # false positive rate
        "precision": tp / (tp + fp) if (tp + fp) else 0.0,
    }


def save(results, mode_name):
    path = f"results_{mode_name}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "label", "verdict", "flagged", "correct", "text"])
        for r in results:
            if r["flagged"] is None:
                correct = "error"
            else:
                correct = (r["label"] == "scam") == r["flagged"]
            w.writerow([r["id"], r["label"], r["verdict"], r["flagged"], correct, r["text"]])
    return path


def report(m, errors, mode_name, path):
    scams = m["tp"] + m["fn"]
    legits = m["fp"] + m["tn"]
    print(f"\n=== {mode_name} ===")
    print(f"Messages scored:     {m['n']}  ({scams} scam, {legits} legit)")
    if errors:
        print(f"Errors (not scored): {errors}")
    print(f"Accuracy:            {m['accuracy']:.1%}")
    print(f"Scams caught:        {m['tp']}/{scams}  ({m['scams_caught']:.1%})")
    print(f"False alarms:        {m['fp']}/{legits}  ({m['false_alarms']:.1%} of legit messages wrongly flagged)")
    print(f"Precision:           {m['precision']:.1%}  (when it says scam, how often it's right)")
    print(f"Saved per-message results to {path}")
    print("\nPitch sentence:")
    print(f'  "On a test set of {m["n"]} messages we collected and labelled, {mode_name} caught '
          f'{m["tp"]} of {scams} scams and wrongly flagged {m["fp"]} of {legits} legitimate messages."')


def main():
    p = argparse.ArgumentParser(description="Evaluate Kaypoh on a labelled test set.")
    p.add_argument("test_set", help="CSV with columns id,text,label")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--baseline", action="store_true", help="run only the keyword baseline")
    g.add_argument("--compare", action="store_true", help="run Kaypoh and the baseline")
    p.add_argument("--delay", type=float, default=0.0,
                   help="seconds to wait between Kaypoh calls (to avoid API rate limits)")
    args = p.parse_args()

    rows = load_test_set(args.test_set)

    def kaypoh(text):
        out = classify(text)
        if args.delay:
            time.sleep(args.delay)
        return out

    modes = []
    if args.baseline:
        modes = [("Keyword baseline", baseline_classify)]
    elif args.compare:
        modes = [("Kaypoh", kaypoh), ("Keyword baseline", baseline_classify)]
    else:
        modes = [("Kaypoh", kaypoh)]

    for name, fn in modes:
        try:
            results, errors = run(rows, fn, name)
        except NotImplementedError as e:
            sys.exit(str(e))
        m = metrics(results)
        path = save(results, name.lower().replace(" ", "_"))
        report(m, errors, name, path)


if __name__ == "__main__":
    main()
