# Log + Log4j nodes (runtime-proven on ACE 13.0.9.0)

Workspace proof: `LOG_APP` / `LOG_MF`, a standalone server, tested 2026-12-10. Builds clean with `mqsicreatebar -cleanBuild`.

The two nodes log to **different places**:

| Node | Writes to | Config needed |
|---|---|---|
| **Log4j** (`ComIbmLog4j`) | your own Log4j 2 appenders (files, etc.) | a log4j2 XML file named in `server.conf.yaml` |
| **Log** (`ComIbmLog`) | the flow's **activity log**, as `BIP10205E` / `BIP10206I` entries. Not the console or stdout | none |

## Log4j node

```yaml
# server.conf.yaml (overrides/)
ResourceManagers:
  Log4jManager:
    configFile: '/var/log/ace/log4j2.xml'   # see log4j2.xml in this folder
```
The Log4j 2 jars ship in `server/log4j/`. The node is loaded by default (`server.components.yaml`: `Log4j`).

| Attribute | Default | Notes |
|---|---|---|
| `loggerName` | `default` | must match a `<Logger name=...>` in your config |
| `logLevel` | `DEBUG` | `DEBUG` / `INFO` / `WARN` / `ERROR` / `FATAL`. Filtered by the logger's level |
| `logText` | `$Environment.Variables.Log4j.LogText$` | text with `$...$` placeholders |

| Test | Result |
|---|---|
| `orders` logger at INFO, node INFO with the default `logText`, after ESQL `SET Environment.Variables.Log4j.LogText = 'Order A1 received'` | `INFO [orders] Order A1 received` in orders.log |
| same logger, node DEBUG | **filtered out**, as configured |
| `logText="static text sku=$Environment.Variables.Sku$ root=$Root.JSON.Data.sku$"` | `sku=Q7 root={Root.JSON.Data.sku}`: **`$Environment...$` resolves, `$Root...$` does not** |
| a node with its own `logText`, run while `Environment.Variables.Log4j.LogText` is set | logged the **Environment text instead of its own `logText`** |

Rules:
- Put the values you want into `Environment` first; `$Root…$` placeholders don't resolve.
- Clear `Environment.Variables.Log4j.LogText` if a later Log4j node should use its own text.
- The node has no `failure` terminal.

## Log node

```xml
<nodes xmi:type="ComIbmLog.msgnode:FCMComposite_1" ... logLevel="error" logMessage="Something went wrong in LOG_MF">
```

| `logLevel` | Activity log entry |
|---|---|
| `info` | `BIP10206I: 'Order received by LOG_MF'` |
| `error` | `BIP10205E: 'Something went wrong in LOG_MF'` |
| `warn`, `warning` | come out as info (`BIP10206I`). There is no warning level. The catalog has a third entry, `BIP10207I` |

To read the entries:
```bash
curl -sk "https://localhost:7600/apiv2/resource-managers/activity-log-manager?log_type=MSGFLOW&application=LOG_APP&library=&message_flow=LOG_MF"
```
Each entry is tagged `NODE=<node name>`. Configure an activity-log file via `ActivityLogManager` in `server.conf.yaml`.

The Log node is a Designer-style node (`applicationConnectorType="logging"`). It also has `mappingInput`/map properties for
JSONata-style message details, which belong with the JSONata family (Tier 2). We tested a **static** `logMessage` only.

## Smoke test

```bash
H=http://localhost:7800/log; j='-H Content-Type:application/json'
curl -s $j -d '{"sku":"A1","qty":4}' $H/order     # orders.log: INFO; audit.log: WARN
curl -s $j -d '{"sku":"Q7","qty":1}' $H/static    # audit.log: ERROR ...; activity log: BIP10205E + BIP10206I
```
