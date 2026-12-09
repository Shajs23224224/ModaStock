"""Verify documentary consistency, not business acceptance or runtime quality."""
from __future__ import annotations

import ast
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/fase-14"
CATALOG = ROOT / "docs/fase-1/02-requisitos.md"
EXPECTED = {f"RF-{i:02}" for i in range(1, 21)} | {f"RNF-{i:02}" for i in range(1, 16)}


def main() -> None:
    catalog = {}
    for line in CATALOG.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\| R[N]?F-\d{2} \|", line):
            rid, description, third, fourth = [x.strip() for x in line.strip("|").split("|")]
            catalog[rid] = (description, third, fourth) if rid.startswith("RF-") else (third, fourth, description)
    assert set(catalog) == EXPECTED, "Catalog ID mismatch"
    with (DOCS / "03-backlog-trazabilidad.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 35 and {r["id"] for r in rows} == EXPECTED
    assert [int(r["orden"]) for r in rows] == list(range(1, 36))
    assert len({r["issue"] for r in rows}) == 35
    stories = (DOCS / "04-historias-aceptacion.md").read_text(encoding="utf-8")
    cases = (DOCS / "02-interesados-procesos.md").read_text(encoding="utf-8")
    crosswalk = (DOCS / "05-evidencia-sena.md").read_text(encoding="utf-8")
    board = (DOCS / "08-tablero-seguimiento.md").read_text(encoding="utf-8")
    sources = set()
    references = 0
    for row in rows:
        rid = row["id"]
        assert all(value and value.strip() for value in row.values()), rid
        assert (row["requisito"], row["prioridad"], row["criterio"]) == catalog[rid], rid
        n = int(rid.split("-")[1]) + (14 if rid.startswith("RF-") else 34)
        assert row["issue"] == f"https://github.com/Shajs23224224/ModaStock/issues/{n}"
        assert f"[{rid}]({row['issue']})" in board, rid
        assert row["estado_tecnico"] in {"Prueba técnica", "Parcial", "Pendiente"}, rid
        assert row["aceptacion"] in {"Pendiente", "Aprobada", "Parcial", "Rechazada"}, rid
        if row["aceptacion"] != "Pendiente":
            assert row["evidencia_aceptacion"] != "Sin acta", (rid, "Acceptance requires evidence")
        for story in re.findall(r"HU-\d{2}", row["historia"]):
            assert f"## {story} " in stories, (rid, story)
        for case in re.findall(r"CU-\d{2}", row["caso_de_uso"]):
            assert f"| {case} " in cases, (rid, case)
        for dep in re.findall(r"R[N]?F-\d{2}", row["dependencias"]):
            assert dep in EXPECTED and dep != rid, (rid, dep)
        sources.update(re.findall(r"PDF-RF-\d{2}", row["fuente"]))
        for entry in row["evidencia_relativa_raiz"].split(";"):
            path, _, symbol = entry.partition("::")
            file = ROOT / path
            assert file.is_file(), (rid, file)
            if symbol:
                nodes = ast.parse(file.read_text(encoding="utf-8"))
                assert any(isinstance(node, ast.FunctionDef) and node.name == symbol for node in ast.walk(nodes)), (rid, symbol)
            references += 1
    assert sources == {f"PDF-RF-{i:02}" for i in range(1, 10)}
    for source in sources:
        assert f"| {source} |" in crosswalk, source
    # Validate Markdown relative links inside the new documentation and README.
    count = 0
    for file in [*DOCS.glob("*.md"), ROOT / "README.md"]:
        for target in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
            if target.startswith(("https://", "http://", "#")):
                continue
            target = target.split("#")[0]
            assert (file.parent / target).exists(), (file.name, target)
            count += 1
    print(f"OK: 35 requirements, 35 issues, 9 PDF identifiers, {references} evidence references, {count} local links.")
    print("Documentary verification only; acceptance and runtime checks are separate.")


if __name__ == "__main__":
    main()
