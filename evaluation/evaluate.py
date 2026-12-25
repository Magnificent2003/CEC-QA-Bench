"""Evaluate a TREC run against single-positive CEC-QA Bench qrels."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from itertools import islice
from pathlib import Path

if __package__:
    from .mapping import load_mapping, mapped_units, source_standard
else:
    from mapping import load_mapping, mapped_units, source_standard


DEFAULT_K = (1, 3, 5, 10)


def load_qrels(path: str | Path) -> dict[str, str]:
    """Read exactly one gold root clause per query."""
    gold = {}
    with open(path, encoding="utf-8-sig") as file:
        for line_no, line in enumerate(file, 1):
            fields = line.rstrip("\r\n").split("\t")
            if len(fields) != 4 or fields[1] != "0" or fields[3] != "1":
                raise ValueError(f"{path}:{line_no}: expected query_id<TAB>0<TAB>clause_id<TAB>1")
            qid, _, clause, _ = fields
            if not qid or any(map(str.isspace, qid)) or qid in gold:
                raise ValueError(f"{path}:{line_no}: invalid or duplicate query ID {qid!r}")
            source_standard(clause)
            gold[qid] = clause
    return gold


def load_run(path: str | Path) -> dict[str, list[str]]:
    """Read a single TREC run. The rank column determines the order."""
    by_query = {}
    run_name = None
    with open(path, encoding="utf-8-sig") as file:
        for line_no, line in enumerate(file, 1):
            fields = line.split()
            if len(fields) != 6 or fields[1] != "Q0":
                raise ValueError(
                    f"{path}:{line_no}: expected query_id Q0 unit_id rank score run_name"
                )
            qid, _, unit, rank_text, score, name = fields
            if run_name is not None and run_name != name:
                raise ValueError(f"{path}:{line_no}: multiple run names")
            run_name = name
            try:
                rank = int(rank_text)
                if rank < 1 or not math.isfinite(float(score)):
                    raise ValueError
            except ValueError:
                raise ValueError(f"{path}:{line_no}: invalid rank or score") from None
            ranks = by_query.setdefault(qid, {})
            if rank in ranks and ranks[rank] != unit:
                raise ValueError(f"{path}:{line_no}: conflicting rank {rank} for {qid}")
            ranks[rank] = unit
    return {qid: [ranks[r] for r in sorted(ranks)] for qid, ranks in by_query.items()}


def evaluate(
    qrels: Mapping[str, str],
    rankings: Mapping[str, Iterable[str]],
    ks: Iterable[int] = DEFAULT_K,
    mapping: Mapping[str, Collection[str]] | None = None,
) -> dict[str, float]:
    """Compute equations (15)–(19) over all queries, including missing rankings."""
    cutoffs = sorted(set(ks))
    if not cutoffs or any(not isinstance(k, int) or k < 1 for k in cutoffs):
        raise ValueError("Expected positive integer cutoffs")
    if not qrels:
        raise ValueError("Empty qrels")
    for qid in rankings:
        if qid not in qrels:
            raise ValueError(f"Query ID absent from qrels: {qid!r}")

    first_hits = Counter()
    same_source = Counter()
    for qid, gold in qrels.items():
        standard = source_standard(gold)
        units = mapped_units(rankings.get(qid, ()), mapping)
        found = False
        for rank, (source, clauses) in enumerate(islice(units, cutoffs[-1]), 1):
            if source == standard:
                same_source[rank] += 1
            if not found and gold in clauses:
                first_hits[rank] += 1
                found = True

    n = len(qrels)
    scores = {}
    for k in cutoffs:
        hits = [(r, count) for r, count in first_hits.items() if r <= k]
        scores[f"Recall@{k}"] = sum(count for _, count in hits) / n
        scores[f"MRR@{k}"] = math.fsum(count / r for r, count in hits) / n
        scores[f"nDCG@{k}"] = math.fsum(count / math.log2(r + 1) for r, count in hits) / n
        # Unfilled positions contribute no source matches. The denominator stays K.
        precision = sum(count for r, count in same_source.items() if r <= k) / (n * k)
        scores[f"CtxPrec@{k}"] = precision
        scores[f"Noise@{k}"] = 1.0 - precision
    return scores


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qrels", type=Path, required=True, help="Four-column gold qrels TSV")
    parser.add_argument("--run", type=Path, required=True, help="Six-column TREC run")
    parser.add_argument(
        "--k", type=int, nargs="+", default=DEFAULT_K, help="Cutoffs (default: 1 3 5 10)"
    )
    parser.add_argument(
        "--mapping", type=Path, help="Optional unit-to-clause TSV for non-clause runs"
    )
    args = parser.parse_args()
    try:
        mapping = load_mapping(args.mapping) if args.mapping else None
        scores = evaluate(load_qrels(args.qrels), load_run(args.run), args.k, mapping)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
