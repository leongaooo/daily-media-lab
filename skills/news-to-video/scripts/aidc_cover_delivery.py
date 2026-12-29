"""Prepare standalone covers for the approved AIDC daily programme."""

import argparse
from datetime import date
import json
from pathlib import Path

from aidc_covers import EFFECTIVE_DATE, render_covers
from daily_editorial import requires_idc_dual_region
from episode import read_json, verify_identity
from production_contract import read_editorial


def cover_date(editorial):
    """Select eligible dual-region episodes by the registered Beijing date."""
    programme_date = date.fromisoformat(editorial.plan["publish_date"])
    if (
        programme_date >= EFFECTIVE_DATE
        and editorial.episode.get("acceptance_contract") == "daily-v1"
        and not editorial.episode.get("confirmed_script")
        and not editorial.episode.get("delivery_receipts")
        and all(package["domain"] == "idc" for package in editorial.packages)
        and requires_idc_dual_region(editorial.plan)
    ):
        return programme_date
    return None


def prepare_covers(episode, production_receipt, label, domestic, overseas, output_dir):
    """Bind the two editorial headlines to a new, still-undelivered production."""
    receipt = read_json(production_receipt)
    if (
        receipt.get("schema_version") != 1
        or receipt.get("kind") != "production_delivery"
        or receipt.get("mode") not in {"new", "revalidate"}
    ):
        raise ValueError("需要正式成片的 production-receipt.json，请核对回执路径")
    # IDC and AIDC share a domain. Only the AIDC column receives these covers.
    if receipt["mode"] == "revalidate" or label != "AIDC":
        return {}

    editorial = read_editorial(episode)
    programme_date = cover_date(editorial)
    if programme_date is None:
        return {}

    # Composed/reviewed stages can advance the episode revision after encoding.
    # The registered plan, evidence packages and locked draft must stay identical.
    binding = editorial.binding()
    draft = editorial.episode.get("draft")
    if (
        receipt["episode"]["episode_id"] != editorial.episode["episode_id"]
        or receipt["plan"] != binding["plan"]
        or receipt["packages"] != binding["packages"]
        or not draft
        or receipt.get("draft") != draft
    ):
        raise ValueError(
            "成片回执与本期节目、计划、新闻包或锁稿不符，请换用本期正式回执"
        )
    verify_identity(draft)
    verify_identity(receipt["artifacts"]["video.mp4"])
    if not domestic or not overseas:
        raise ValueError("本期 AIDC 封面需要国内和海外各一条短标题，请按锁稿补齐")
    return render_covers(programme_date, domestic, overseas, output_dir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", type=Path, required=True)
    parser.add_argument("--production-receipt", type=Path, required=True)
    parser.add_argument("--label", choices=("AIDC", "IDC"), required=True)
    parser.add_argument("--domestic")
    parser.add_argument("--overseas")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        covers = prepare_covers(**vars(args))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({"covers": covers}, default=str, ensure_ascii=False))


if __name__ == "__main__":
    main()
