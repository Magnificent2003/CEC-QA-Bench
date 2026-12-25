"""Map ranked retrieval units to source clauses (CEC-QA Bench, Section 5.2)."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping
from pathlib import Path


def source_standard(clause_id: str) -> str:
    """Read the standard without modifying the clause ID, including any #2 suffix."""
    standard, _, clause = clause_id.partition("::")
    if (
        not standard
        or not clause
        or ":" in standard
        or ":" in clause
        or any(map(str.isspace, clause_id))
    ):
        raise ValueError(f"Expected STANDARD::CLAUSE, got {clause_id!r}")
    return standard


def load_mapping(path: str | Path) -> dict[str, set[str]]:
    """Read one unit_id<TAB>source_clause_id pair per row, without a header."""
    mapping = {}
    with open(path, encoding="utf-8-sig") as file:
        for line_no, line in enumerate(file, 1):
            fields = line.rstrip("\r\n").split("\t")
            if len(fields) != 2 or not fields[0] or any(map(str.isspace, fields[0])):
                raise ValueError(f"{path}:{line_no}: expected unit_id<TAB>source_clause_id")
            unit, clause = fields
            source_standard(clause)
            mapping.setdefault(unit, set()).add(clause)
    return mapping


def mapped_units(
    ranking: Iterable[str], mapping: Mapping[str, Collection[str]] | None = None
) -> Iterator[tuple[str, Collection[str]]]:
    """Yield one (standard, clauses) per distinct unit, in first-occurrence order."""
    seen = set()
    for unit in ranking:
        if unit in seen:
            continue
        seen.add(unit)
        if mapping is None:
            yield source_standard(unit), (unit,)
            continue

        clauses = mapping.get(unit)
        if not clauses:
            raise ValueError(f"No source clauses for retrieval unit {unit!r}")
        standards = {source_standard(clause) for clause in clauses}
        if len(standards) != 1:
            raise ValueError(f"Ambiguous source standard for retrieval unit {unit!r}")
        (standard,) = standards
        yield standard, clauses
