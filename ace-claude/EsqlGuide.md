# ACE ESQL Guide

Companion to `SKILL.md` (full ESQL mechanics: REFERENCE/MOVE, CARDINALITY, DECLARE placement, datetime, reserved words). This file adds three topics not covered there: BROKER SCHEMA placement, a step-by-step XML→JSON guide, and validity guardrails.

---

## BROKER SCHEMA

**Default: omit it.** Place `.esql` files in the Application project root and use the `#`-only `computeExpression`:

```
computeExpression="esql://routine/#ModuleName.Main"
```

Only add `BROKER SCHEMA` when the user requests it explicitly, or when the file lives in a subdirectory (e.g. a Shared Library with package-style layout). The schema segment is the dot-separated path of the subdirectory:

```
MY_LIB/com/example/transform/MapOrder.esql
```
```sql
BROKER SCHEMA com.example.transform;

CREATE COMPUTE MODULE MapOrder
    CREATE FUNCTION Main() RETURNS BOOLEAN
    BEGIN
        RETURN TRUE;
    END;
END MODULE;
```
```
computeExpression="esql://routine/com.example.transform#MapOrder.Main"
```

**Quick reference:**

| `.esql` location | BROKER SCHEMA? | `computeExpression` |
|---|---|---|
| Project root | No | `esql://routine/#ModuleName.Main` |
| Subdirectory `a/b/c/` | Yes — `a.b.c` | `esql://routine/a.b.c#ModuleName.Main` |

---

## XML → JSON Transformation

> **Never** use a direct tree assignment to convert domains:
> ```sql
> SET OutputRoot.JSON.Data = InputRoot.XMLNSC.SomeElement;  -- WRONG
> ```
> This copies the XML tree structure verbatim and produces duplicate keys for every repeated element.

Follow these four steps in order.

### Step 1 — Build a repeatability table first

Before writing any ESQL, examine the XML input and ask for every element at every nesting level: *can more than one of these appear as siblings under the same parent?* If yes, that element maps to a JSON array — no exceptions.

| XML element | Repeats? | JSON mapping |
|---|---|---|
| `SaleList/Invoice` | yes | JSON.Array |
| `Invoice/Initial` | yes | JSON.Array |
| `Invoice/Item` | yes | JSON.Array |
| `Item/Code` | yes | JSON.Array |
| `Invoice/Surname` | no | scalar |

Do not write code until this table is complete.

### Step 2 — Initialise the output domain

```sql
SET OutputRoot.Properties = InputRoot.Properties;
CREATE LASTCHILD OF OutputRoot DOMAIN 'JSON';
CREATE FIELD OutputRoot.JSON.Data;
```

Do not use `SET OutputRoot.JSON.Data = NULL` — it does not establish the JSON domain correctly in ACE.

### Step 3 — Declare JSON arrays before populating them

Use `CREATE FIELD ... IDENTITY (JSON.Array)` for every repeating element before adding items. Do not rely on indexed `SET` alone to create the array.

```sql
CREATE FIELD OutputRoot.JSON.Data.SaleList IDENTITY (JSON.Object)SaleList;
CREATE FIELD OutputRoot.JSON.Data.SaleList.Invoice IDENTITY (JSON.Array)Invoice;
```

### Step 4 — Iterate with REFERENCE + WHILE LASTMOVE + index counter

Use `DECLARE ... REFERENCE TO element[1]` + `WHILE LASTMOVE` + `MOVE ... NEXTSIBLING NAME '...'` for cross-domain output. Keep an explicit integer counter for the output index. Always read XMLNSC scalar values with `FIELDVALUE()` — a bare reference returns a tree node, not a string.

> `FOR item AS path.Item[] DO` is valid ESQL and fine for pure reads or same-domain aggregation. For cross-domain output with arrays you need the counter form below.

```sql
DECLARE invoiceRef   REFERENCE TO InputRoot.XMLNSC.SaleEnvelope.SaleList.Invoice[1];
DECLARE invoiceIndex INTEGER 1;
WHILE LASTMOVE(invoiceRef) DO
    CREATE LASTCHILD OF OutputRoot.JSON.Data.SaleList.Invoice IDENTITY (JSON.Object)Item;

    SET OutputRoot.JSON.Data.SaleList.Invoice.Item[invoiceIndex].Surname = FIELDVALUE(invoiceRef.Surname);
    SET OutputRoot.JSON.Data.SaleList.Invoice.Item[invoiceIndex].Balance = FIELDVALUE(invoiceRef.Balance);

    -- nested array
    CREATE FIELD OutputRoot.JSON.Data.SaleList.Invoice.Item[invoiceIndex].Initial IDENTITY (JSON.Array)Initial;
    DECLARE initialRef   REFERENCE TO invoiceRef.Initial[1];
    DECLARE initialIndex INTEGER 1;
    WHILE LASTMOVE(initialRef) DO
        SET OutputRoot.JSON.Data.SaleList.Invoice.Item[invoiceIndex].Initial.Item[initialIndex] = FIELDVALUE(initialRef);
        SET initialIndex = initialIndex + 1;
        MOVE initialRef NEXTSIBLING NAME 'Initial';
    END WHILE;

    SET invoiceIndex = invoiceIndex + 1;
    MOVE invoiceRef NEXTSIBLING NAME 'Invoice';
END WHILE;
```

Use `DECLARE REFERENCE` variables for heavily nested input paths to avoid repeated navigation:

```sql
DECLARE saleEnvelope REFERENCE TO InputRoot.XMLNSC.SaleEnvelope;
DECLARE saleList     REFERENCE TO saleEnvelope.SaleList;
```

---

## Quick reference — REFERENCE / FIELDVALUE / CREATE

| Intent | Correct form |
|---|---|
| Navigate to a subtree for repeated access | `DECLARE x REFERENCE TO path;` |
| Read a scalar from XMLNSC into another domain | `FIELDVALUE(ref.Field)` |
| Create a JSON array container | `CREATE FIELD path IDENTITY (JSON.Array)name;` |
| Create a JSON object item inside an array | `CREATE LASTCHILD OF arr IDENTITY (JSON.Object)Item;` |

---

## Transformation fidelity

- Preserve the requested message domain and target structure exactly — do not silently change XML→JSON into XML→XML or any other transformation
- Do not invent element names, field names, wrapper objects, calculations, enrichment, or derived values unless the user explicitly asks for them
- If the user provides an expected output shape or reference ESQL, match it as closely as possible

---

## Validity guardrails

These do **not** exist in ACE ESQL:

| Invalid | Use instead |
|---|---|
| `DOUBLE` data type | `DECIMAL`, `FLOAT`, or `INTEGER` |
| `RANDOM()` function | `RAND()` |
| `CREATE OUTPUTROOT DOMAIN(...)` | Does not exist — do not generate |
| `SET OutputRoot.JSON.Data = NULL` | `CREATE LASTCHILD OF OutputRoot DOMAIN 'JSON'` + `CREATE FIELD OutputRoot.JSON.Data` |
| `JSON.String` / `JSON.Number` / `JSON.Boolean` scalar types | Assign the scalar directly: `SET outRef.Field = value` |

These **are** valid — do not replace or second-guess them:

| Construct | What it does |
|---|---|
| `FIELDVALUE(ref)` | Returns the scalar value of a tree node |
| `LASTMOVE(ref)` | Returns `TRUE` if the previous MOVE succeeded |
| `MOVE ref NEXTSIBLING NAME 'X'` | Advances to the next same-named sibling |
| `CREATE FIELD ... IDENTITY (JSON.Array)` | Creates a typed JSON array node |
| `CREATE LASTCHILD ... IDENTITY (JSON.Object)` | Creates a JSON object node inside an array |
| `TYPE JSON.Object` | Valid type qualifier for JSON node creation |
| `BROKER SCHEMA a.b.c` | Declares the ESQL file's schema package |
