"""Render a shareable results table from the Agreement export, omitting private clips."""

import argparse
import csv
from pathlib import Path


def render(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as data:
        rows = list(csv.DictReader(data))
    yield from table(rows)


def proposal_summary(rows, version):
    """Compare first judgments for scored orders only, separated by exposure."""
    for flag, group in (("True", "Blind"), ("False", "Previously exposed")):
        scored = [
            r
            for r in rows
            if r["blind"] == flag and r["action_match"] in ("True", "False")
        ]
        if not scored:
            continue
        text_hits = sum(
            r["b1"] == r["reviewer_action"]
            and (
                r["b1"] != "Confirm" or r["b1_edit"].split(".")[0] == r["reviewer_line"]
            )
            for r in scored
        )
        audio_hits = sum(r["action_match"] == "True" for r in scored)
        proposals = [r for r in scored if r["action"] == "Confirm"]
        same = sum(r["action_match"] == "True" for r in proposals)
        other = sum(r["reviewer_action"] == "Confirm" for r in proposals) - same
        extra = sum(
            r["reviewer_action"] == "Confirm" and r["action"] != "Confirm"
            for r in scored
        )
        yield (
            f"**{group} · {len(scored)} scored orders.** "
            f"B1 matched the listener’s action and line on {text_hits}/{len(scored)} "
            f"and {version} on {audio_hits}/{len(scored)}. {version} proposed a change "
            f"on {len(proposals)}. The listener chose the same line on {same}, "
            f"the other line on {other} and no specific change on {len(proposals) - same - other}. "
            f"The listener proposed a change on {extra} of the remaining {len(scored) - len(proposals)}."
        )
        yield ""


def table(rows):
    if not rows or len({r["report"] for r in rows}) != 1:
        raise ValueError("Use one nonempty Agreement export.")
    if any(r["policy"] not in ("P1", "P2") for r in rows):
        raise ValueError(
            "Restore the default policy and export the primary report before publishing."
        )
    version = rows[0]["policy"]
    public = [r for r in rows if r["split"] != "Private"]

    def safe(v):
        return (
            v.replace("|", r"\|")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", " ")
        )

    def rate(field, blind="True"):
        values = [
            r[field]
            for r in public
            if r["blind"] == blind and r[field] in ("True", "False")
        ]
        return f"{values.count('True')}/{len(values)}" if values else "N/A"

    yield "# Labels and model results"
    yield ""
    yield f"Report `{safe(rows[0]['report'])}` · Q1 · B1 and {version} · {len(public)} public cases · {len(rows) - len(public)} private cases omitted"
    yield ""
    yield f"Blind focus matches {rate('focus_match')}. Blind action and line matches {rate('action_match')}."
    yield ""
    yield f"Previously exposed focus matches {rate('focus_match', 'False')}. Exposed action and line matches {rate('action_match', 'False')}."
    yield ""
    yield from proposal_summary(public, version)
    yield "Agreement uses the listener’s first judgment. Confirmations must match the line. The last two result columns distinguish listener disagreements from scripted outcomes. Unclear responses count in focus agreement."
    yield ""
    yield "Demo and holdout rows use synthetic speech. Role-play rows use authorized recordings. Targets measure question selection. No transaction outcomes were observed."
    yield ""
    yield f"| Clip | Source | Origin | Blind | Reviewer focus | Model focus | Reviewer action and line | B1 | {version} | Target | Listener disagreement with audio | Scripted outcome | Exclusions |"
    yield "|" + "---|" * 13
    for r in public:

        def join(*fields):
            return " ".join(r[k] for k in fields if r[k] and r[k] != "N/A") or "—"

        differences = [
            label
            for field, label in (
                ("focus_match", "Focus"),
                ("action_match", "Action or line"),
            )
            if r[field] == "False"
        ]
        agreement = ", ".join(differences) or (
            "None" if r["action_match"] == r["focus_match"] == "True" else "—"
        )
        cells = [
            r["clip"],
            r["source"],
            r["origin"],
            r["blind"],
            r["reviewer_focus"],
            r["top"],
            join("reviewer_action", "reviewer_line"),
            join("b1", "b1_edit"),
            join("action", "audio_edit" if "audio_edit" in r else "p1_edit"),
            r["target"],
            agreement,
            r["outcome"],
            join("agreement_exclusion", "comparison_exclusion"),
        ]
        yield "| " + " | ".join(map(safe, cells)) + " |"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, help="CSV exported from Agreement")
    args = parser.parse_args()
    try:
        print("\n".join(render(args.csv_path)))
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
