# audit

`pbi-retrofit audit REPORT` reads a report (PBIP, PBIR format) and lists what is broken or probably
wrong. It changes nothing and needs no template or layout file. Like every command, it works only on
your machine.

```bash
pbi-retrofit audit ./MyReport
pbi-retrofit audit ./MyReport --json      # one object per finding: level, code, page, visual, detail
pbi-retrofit audit ./MyReport -o audit.txt
```

The exit code is 1 when there is at least one problem, so it can run in a pipeline.

## Problems: something is broken

| Code | Meaning |
| --- | --- |
| `ref` | A field that is not in the semantic model, a button that goes to a page or bookmark that does not exist, an image missing from `report.json`, a group that does not exist, a measure named like a column of its table or like another measure (Power BI Desktop will not open the model) |

## Warnings: probably not what the author wanted

| Code | Meaning |
| --- | --- |
| `textbox` | The text of a text box probably does not fit its height: Power BI may show a scroll bar. Only boxes clearly too short are reported (the size is estimated from the metadata) |
| `card_label` | A one-value card shows the visual title and also its own label: the name appears twice |
| `outside` | A visible visual crosses the page edge: it is cut, or the page stretches when exported |
| `hidden_filter` | A hidden slicer (or a slicer in a hidden group) has a saved selection: it filters the page and readers cannot see it |
| `orphan` | A bookmark points to a page or visuals that no longer exist |

## Notes: worth knowing before a change


| Code | Meaning |
| --- | --- |
| `no_alt_text` | {count} visible charts, tables, matrices or cards have no alt text: screen-reader users may miss their purpose |
| `covered` | A data visual is fully covered by another one: readers never see it |
| `composed` | The page is drawn by hand (many cards, stacked visuals, buttons opening bookmarks): a migration should keep its body (`body: keep`) |
| `theme` | Visuals take part of their content from the theme (for example "value (percent)" labels): a theme change would alter them. `migrate` keeps them |
| `nofields` | The semantic model is not next to the report, so fields could not be checked |
