"""Point out problems in a report without changing anything.

The easiest way to try pbi-retrofit on a report of your own: no template, no layout file. It brings
together the checks the migration already relies on (references, text that does not fit, cards that
show their title twice) and a few that only matter to whoever maintains the report (visuals outside
the page, filters hidden in slicers nobody sees, visuals covered by others).

Three levels: a *problem* is broken (a field, a link or an image that does not exist); a *warning*
is probably not what the author wanted; a *note* is worth knowing before changing the report.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from .core.aliases import kind, page_aliases
from .core.expr import literal_value
from .core.fit import card_shows_title_and_label, textbox_too_short
from .core.project import Project
from .inventory import _composed, _hidden_behind, _is_hidden
from .transforms.clean_orphan_bookmarks import orphan_bookmarks
from .transforms.freeze_theme_defaults import pending
from .validate import references

LEVELS = ("problem", "warning", "note")
TEXT_SLACK = 0.85           # report a text box only when clearly too short: the estimate is rough
EDGE = 2                    # px a visual may cross the page edge before it counts


@dataclass
class Finding:
    level: str              # problem | warning | note
    code: str               # key of the message in i18n: audit.<code>
    page: str | None = None
    visual: str | None = None
    detail: dict | None = None

def _has_alt_text(v: dict) -> bool:
    """Return whether a visual has a non-empty literal alt-text description."""
    general = (
        v.get("visual", {})
        .get("visualContainerObjects", {})
        .get("general", [])
    )
    return any(
        isinstance(entry, dict)
        and isinstance(
            value := literal_value(entry.get("properties", {}).get("altText")),
            str,
        )
        and value.strip()
        for entry in general
    )


def _slicer_has_selection(v: dict) -> bool:
    return any("filter" in e.get("properties", {}) for e in v.get("visual", {}).get("objects", {}).get("general", []))


def audit(project: Project) -> list[Finding]:
    out: list[Finding] = []
    pages = {p.name: p for p in project.pages}
    names = {p.name: {n: a for a, n in page_aliases(p)[0].items()} for p in project.pages}

    def where(page_name, visual_name):
        return (pages[page_name].display_name if page_name in pages else page_name,
                names.get(page_name, {}).get(visual_name, visual_name))

    # problems: references that do not resolve
    by_display = {p.display_name: p.name for p in project.pages}
    for prob in references(project):
        page, _, visual = prob.where.partition(" / ")
        page = page.removeprefix("page ")
        if visual and page in by_display:
            visual = names[by_display[page]].get(visual, visual)
        out.append(Finding("problem", "ref", page, visual or None, {"detail": prob.detail}))

    for p in project.pages:

        missing_alt_text = sum(
            1
            for v in p.visuals.values()
            if "visual" in v
            and not _is_hidden(p, v)
            and kind(v) in ("chart", "table", "matrix", "card")
            and not _has_alt_text(v)
        )
        if missing_alt_text:
            out.append(Finding(
                "note", "no_alt_text", p.display_name, None,
                {"count": missing_alt_text},
            ))

        width, height = float(p.meta.get("width") or 1280), float(p.meta.get("height") or 720)
        for v in p.visuals.values():
            if "visual" not in v:
                continue
            page, alias = where(p.name, v["name"])
            short = textbox_too_short(v, TEXT_SLACK)
            if short:
                out.append(Finding("warning", "textbox", page, alias, {"need": short[0], "have": round(short[1])}))
            if card_shows_title_and_label(v):
                out.append(Finding("warning", "card_label", page, alias))
            hidden = _is_hidden(p, v)
            if not hidden:
                x, y = p.absolute(v)
                w, h = v["position"].get("width", 0), v["position"].get("height", 0)
                if x < -EDGE or y < -EDGE or x + w > width + EDGE or y + h > height + EDGE:
                    out.append(Finding("warning", "outside", page, alias,
                                       {"right": round(x + w), "bottom": round(y + h),
                                        "width": round(width), "height": round(height)}))
            if kind(v) == "slicer" and hidden and _slicer_has_selection(v):
                out.append(Finding("warning", "hidden_filter", page, alias))
            if not hidden and kind(v) in ("chart", "table", "matrix", "visual") and _hidden_behind(p, v):
                out.append(Finding("note", "covered", page, alias))
        reasons = _composed(p, sorted(p.visuals.values(), key=lambda v: p.absolute(v)[1]))
        if reasons and p.meta.get("type") != "Tooltip":
            out.append(Finding("note", "composed", p.display_name, None, {"reasons": reasons}))


    broken = {f.page for f in out if f.level == "problem" and f.page}
    for name in orphan_bookmarks(project):
        label = project.bookmarks.get(name, {}).get("displayName", name)
        if f"bookmark {label}" not in broken:                 # already a problem above
            out.append(Finding("warning", "orphan", None, None, {"bookmark": label}))

    themed = {(pg.name, v["name"]) for pg, v, _, _ in pending(project)}
    if themed:
        out.append(Finding("note", "theme", None, None, {"count": len(themed)}))
    if not (project.model_dir and project.model_dir.is_dir()):
        out.append(Finding("note", "nofields"))
    order = {lv: i for i, lv in enumerate(LEVELS)}
    return sorted(out, key=lambda f: (order[f.level], f.page or "", f.code, f.visual or ""))


def as_dicts(findings: list[Finding]) -> list[dict]:
    return [{k: v for k, v in asdict(f).items() if v is not None} for f in findings]
