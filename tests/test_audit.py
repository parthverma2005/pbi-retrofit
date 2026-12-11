"""The audit points out problems and changes nothing."""
import hashlib
import json

from conftest import EXAMPLES, REPORT
from pbi_retrofit.audit import audit
from pbi_retrofit.cli import main
from pbi_retrofit.core.project import Project

HUB = EXAMPLES / "report-hub"


def codes(findings, level=None):
    return [(f.code, f.page, f.visual) for f in findings if level is None or f.level == level]


def digest(folder):
    h = hashlib.sha256()
    for f in sorted(folder.rglob("*")):
        if f.is_file():
            h.update(str(f.relative_to(folder)).encode() + f.read_bytes())
    return h.hexdigest()


def test_sales_example_problems():
    found = audit(Project.open(REPORT))
    problems = codes(found, "problem")
    assert ("ref", "Overview", "chart-discount-rate") in problems                 # field that does not exist
    assert any(p and p.startswith("bookmark Old view") for _, p, _ in problems)   # bookmark of a removed page
    assert not any(c == "orphan" for c, _, _ in codes(found))                     # reported once, as a problem


def test_hub_example_notes_only():
    found = audit(Project.open(HUB))
    assert codes(found, "problem") == [] and codes(found, "warning") == []
    notes = codes(found, "note")
    assert ("composed", "Details", None) in notes and ("composed", "Grid", None) in notes
    assert ("covered", "Overview", "chart-trend-old-hidden-behind") in notes


def test_warnings(report_copy):
    pages = report_copy / "Sales.Report" / "definition" / "pages" / "b0a3f9acf3bf6b156c14" / "visuals"

    def edit(name, fn):
        f = pages / name / "visual.json"
        v = json.loads(f.read_text(encoding="utf-8"))
        fn(v)
        f.write_text(json.dumps(v), encoding="utf-8")

    lit = lambda x: {"expr": {"Literal": {"Value": x}}}                          # noqa: E731
    selection = {"filter": {"Version": 2, "From": [{"Name": "s", "Entity": "Sales", "Type": 0}],
                            "Where": [{"Condition": {"In": {"Expressions": [{"Column": {
                                "Expression": {"SourceRef": {"Source": "s"}}, "Property": "Region"}}],
                                "Values": [[{"Literal": {"Value": "'North'"}}]]}}}]}}
    # a hidden slicer that still filters, a chart crossing the page edge, a one-value card shown twice
    edit("f871163b63f4ff2d4987", lambda v: (v.update(isHidden=True),
                                            v["visual"]["objects"].setdefault("general", []).append({"properties": selection})))
    edit("38de651b34e5603866a6", lambda v: v["position"].update(x=1100))
    edit("2cd053d99f8a2201790a", lambda v: (
        v["visual"]["query"]["queryState"]["Data"].update(projections=v["visual"]["query"]["queryState"]["Data"]["projections"][:1]),
        v["visual"].setdefault("visualContainerObjects", {}).update(title=[{"properties": {"show": lit("true"), "text": lit("'Total'")}}])))
    before = digest(report_copy)
    warnings = {c for c, _, _ in codes(audit(Project.open(report_copy)), "warning")}
    assert {"hidden_filter", "outside", "card_label"} <= warnings
    assert digest(report_copy) == before                                         # nothing was written


def test_cli(tmp_path, capsys):
    assert main(["--lang", "pt", "audit", str(HUB), "-o", str(tmp_path / "audit.txt")]) == 0
    out = capsys.readouterr().out
    assert "Auditoria de 'Hub'" in out and "página desenhada à mão" in out
    assert (tmp_path / "audit.txt").read_text(encoding="utf-8").startswith("Auditoria de 'Hub'")
    assert main(["audit", str(REPORT), "--json"]) == 1                           # problems: exit code 1
    data = json.loads(capsys.readouterr().out)
    assert {d["level"] for d in data} >= {"problem", "warning"}

def test_no_alt_text_note(report_copy):
    pages = report_copy / "Sales.Report" / "definition" / "pages"
    found = audit(Project.open(report_copy))

    findings = [
        f for f in found
        if f.code == "no_alt_text"
    ]

    # One finding per affected page, with a count.
    assert findings
    assert len(findings) == len({f.page for f in findings})
    assert all(f.level == "note" for f in findings)
    assert all(f.visual is None for f in findings)
    assert all(f.detail and f.detail["count"] > 0 for f in findings)

    # Hide a chart and verify it is no longer counted.
    page = pages / "b0a3f9acf3bf6b156c14" / "visuals"
    chart = page / "1c33eb7ab996e26bbb11" / "visual.json"
    data = json.loads(chart.read_text(encoding="utf-8"))
    data["isHidden"] = True
    chart.write_text(json.dumps(data), encoding="utf-8")

    updated = audit(Project.open(report_copy))
    updated_findings = [
        f for f in updated
        if f.code == "no_alt_text"
    ]

    original_page = next(
        f for f in findings
        if f.page == "Overview"
    )
    updated_page = next(
        f for f in updated_findings
        if f.page == "Overview"
    )

    assert updated_page.detail["count"] == original_page.detail["count"] - 1