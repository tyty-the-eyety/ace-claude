# Database node family: Database, DatabaseInput, DatabaseRoute (+ why not DataInsert/Update/Delete)

Runtime-proven on ACE 13.0.9.0 against PostgreSQL on 2026-12-10.
- **Workspace proof:** `DB_NODES_APP` / `DB_NODES_MF`.
- **ODBC** (Database, DatabaseInput) uses DSN `PGDB`. Set it up as in `ace-claude/ODBC.md`: odbc.ini, an `odbc` vault credential named after the DSN, and `ODBCINI` exported at server start.
- **JDBC** (DatabaseRoute) uses the `{POLICY_DEMO_POLICIES}:DevPG` JDBCProviders policy. Set it up as in `ace-claude/JDBC.md`.
- `/db/setup` creates and seeds the three tables (`ace_orders`, `ace_regions`, `ace_order_events`).

## Database node: ESQL against the DB, message passes through

```xml
<nodes xmi:type="ComIbmDatabase.msgnode:FCMComposite_1" ... dataSource="PGDB"
       statement="esql://routine/#DB_NODES_MF_InsertOrder.Main">
```
- The ESQL is a **`CREATE DATABASE MODULE`** with `Main()`. It sees `Root`, `LocalEnvironment` and `Environment`, and writes to the DB
  through `PASSTHRU` (or ESQL `INSERT/UPDATE/DELETE ... Database.x`).
- The message leaves on `out` **unchanged**. Use a Compute node if you need to change it.
- A DB error such as a duplicate key throws (`throwExceptionOnDatabaseError` defaults to true). An HTTP flow without a handler returns 500
  with BIP2322E SQL State 23000 in the fault.
- `transaction` defaults to `automatic`, so the DB work commits or rolls back with the flow.

| Endpoint | Result |
|---|---|
| `/db/insert`, `/db/update`, `/db/delete` (one Database node each) | rows changed as expected, confirmed by `/db/get` (a Compute node with `dataSource` + PASSTHRU SELECT) |
| `/db/insert` with a duplicate id | **500**, BIP2322E 23000 duplicate key |

## DataInsert / DataUpdate / DataDelete: not usable from hand-written flows

Their `statement` property is a **graphical map** (Toolkit `MappingRootPropertyEditor`), not ESQL.
- With an `esql://` value, **`ibmint package` crashes** (`MissingResourceException ... ibmnodesresources`, BIP15206E).
- `mqsicreatebar` reports `Unable to locate map named "<Module>#Main"`.

Use a **Database** node with a `DATABASE` module: it does the same work. These three nodes are parked with the graphical Mapping work.

## DatabaseRoute: route on a looked-up column value (JDBC)

Same grid encoding as DatabaseRetrieve (see `examples/dbnode/README.md`):
- `sqlQuery` runs verbatim.
- An `operator="ASC"` row declares each SELECT column.
- Predicate rows bind the `?` markers from `$Body/...`.

Filter rows are XPath over **`$<table>_<column>`** variables, each mapped to a **dynamic terminal**:
```xml
<nodes xmi:type="ComIbmDatabaseRoute.msgnode:FCMComposite_1" ... dataSourceName="{POLICY_DEMO_POLICIES}:DevPG"
       distributionMode="first"
       sqlQuery="SELECT ace_regions.tier FROM ace_regions WHERE ace_regions.region = ? ORDER BY ace_regions.tier ASC">
  <outTerminals terminalNodeID="gold" dynamic="true" label="gold"/>
  <outTerminals terminalNodeID="silver" dynamic="true" label="silver"/>
  <queryElements tableName="ace_regions" columnName="tier" operator="ASC"/>
  <queryElements tableName="ace_regions" columnName="region" operator="=" valueType="Element" value="$Body/Data/region"/>
  <filterTable filterPattern="$ace_regions_tier = 'gold'" routingOutputTerminal="gold"/>
  <filterTable filterPattern="$ace_regions_tier = 'silver'" routingOutputTerminal="silver"/>
</nodes>
```
Connections from a dynamic terminal use the bare name (`sourceTerminalName="gold"`). Static terminals are `default`, `keyNotFound` and `failure`.

| Request region | DB row | Terminal |
|---|---|---|
| EU | tier gold | **gold** |
| US | tier silver | **silver** |
| LATAM | tier bronze (no filter matches) | **default** |
| MARS | no row | **keyNotFound** |

`mqsicreatebar -cleanBuild` reports the same three false errors as for DatabaseRetrieve ("Mandatory table name property is is
not valid ... row '1'", "Unset mandatory property Value Type/Value"). Package with `ibmint`, which builds, deploys and runs cleanly.

## DatabaseInput: poll an event table

```xml
<nodes xmi:type="ComIbmDatabaseInput.msgnode:FCMComposite_1" ... dataSource="PGDB"
       databaseInputExpression="esql://routine/#DB_NODES_MF_OrderEvents" waitInterval="3">
```
Note there is **no `.Main`**. The ESQL is a **`CREATE DATABASEEVENT MODULE`** with four procedures. The Toolkit template lives in the
`esql.lang` plugin's `EsqlUtil` class.

| Procedure | Called | Must do |
|---|---|---|
| `ReadEvents(IN NewEvents REFERENCE)` | each poll, in its own transaction (committed before dispatch) | create `NewEvents.Event[n]`, each with a **`Key`** field and a **`Usr`** folder (case-sensitive). ACE won't re-dispatch a `Key` that is already in flight. With PASSTHRU, alias the columns as `"Usr"`/`"Key"` in double quotes |
| `BuildMessage(IN DispatchedEvent REFERENCE)` | once per event, in the flow transaction | build `Root` (e.g. `Root.JSON.Data...`) from `DispatchedEvent.Usr.*` |
| `EndEvent(IN DispatchedEvent REFERENCE)` | after the flow finishes with the event, same transaction | delete the event row, or mark it processed |
| `HandleDatabaseError(IN FunctionName CHARACTER)` | your EXIT HANDLERs call it | **required by the Toolkit validator**. The runtime runs without it |

| Test | Result |
|---|---|
| tables missing at start | ReadEvents fails each poll (BIP3243E + SQL 42S02) and recovers by itself once `/db/setup` has run |
| `/db/event` × 2 | two messages on `DB.EVENTS.OUT`, each with the joined order row. Events marked `P` and never redelivered |

## Smoke test

```bash
runmqsc TEST_QM < dbfamily_queues.mqsc
H=http://localhost:7800/db; j='-H Content-Type:application/json'
curl -s $j -d '{}' $H/setup
curl -s $j -d '{"id":1,"sku":"A1","qty":4,"region":"EU"}' $H/insert
curl -s $j -d '{"region":"EU"}' $H/route      # {"terminal":"gold",...}
curl -s $j -d '{"id":1}' $H/event; sleep 5
/opt/mqm/samp/bin/amqsget DB.EVENTS.OUT TEST_QM
```
