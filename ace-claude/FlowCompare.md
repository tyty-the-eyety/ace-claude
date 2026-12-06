# Comparing two .msgflow files

Use this when asked to compare two or more ACE Toolkit `.msgflow` files (not ACE Designer YAML).

## Report for each flow

- Path on disk and last-modified time
- Project (plus broker-schema folder if not in the project root)
- Version (`eClassifiers/version@string`), if set
- Node count, and which **input nodes** it has (what triggers it)

## Then report the differences that affect behaviour

- **Nodes** added or removed (by type and label). Call out ones that don't affect data — Trace, Passthrough, Log.
- **Wiring**: changed paths and terminals; any non-input node with **no input terminal connected**.
- **Properties**, especially `messageDomainProperty` (changes parsing and therefore routing), `computeExpression` / `computeMode`, queue names and URLs.
- **UDPs** — changes in `propertyOrganizer` / `eStructuralFeatures`.
- **Dynamic terminals** (Route, Collector and similar): connections use the bare terminal name (e.g. `sourceTerminalName="publishRoute"`) — compare those names, not an `OutTerminal.` form.
- **Table properties** stored as repeated elements (Route `filterTable`, Collector inputs): compare the rows, not the XML order.

## Ignore cosmetic-only changes

Mention once that the flow may *look* different in the Toolkit, but don't list them:

- node `location`
- `colorGraphic16` / `colorGraphic32`
- `nodeLayoutStyle` on `eClassifiers`
- `stickyBoard` / `stickyNote` content

## Finish with diagrams

One mermaid diagram per flow: nodes as boxes, each wired terminal as a labelled arrow.
