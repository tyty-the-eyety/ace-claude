# Flow-control nodes: Throw, Terminate, Validate, ResetContentDescriptor (runtime-proven on ACE 13.0.9.0)

Workspace proof: `CONTROL_NODES_APP` — `CONTROL_MF` (one HTTP endpoint per behaviour) and
`TERMINATE_MQ_MF` (Terminate over MQ). Standalone server, MQ `TEST_QM`, all tests 2026-12-09.

## Throw: raise a UserException

| Attribute | Meaning |
|---|---|
| `messageNumber` | BIP catalog message number (default 3001) |
| `messageText` | your text. It arrives as an **Insert**, not as `Text` |
| `messageCatalog` | your own catalog. Leave it empty to use the BIP catalog |

What a catch path sees (TryCatch → Compute, walk `InputExceptionList` to the deepest entry that has a `Number`):
```
UserException.Number    = 3001
UserException.Text      = 'User exception thrown by throw node'   ← catalog text for 3001, NOT messageText
UserException.Insert[1].Text = 'Order rejected by policy'         ← messageText
UserException.Insert[2].Text = 'CONTROL_MF.throw_reject'          ← node name
```
If nothing catches it, an HTTP flow returns **500** with a SOAP-Fault XML body. With `messageNumber=3002`,
the fault text reads `BIP3002I: Exception thrown by throw node '<node>'; text is '<messageText>'`.
So read your text from `Insert[1]` and don't match on `Text`.

## Terminate: end the flow on purpose (new since 13.0.2)

| Attribute | Values |
|---|---|
| `terminateMode` | `commit` (default) / `rollback` |
| `statusCode` | HTTP status, rollback only (default 500) |
| `reason` | free text |

| Case | Result |
|---|---|
| HTTP + commit | **204 No Content**, empty body |
| HTTP + rollback, `statusCode=503` | **503**, ACE's default HTML error page, header `X-Original-HTTP-Status-Code: 503` |
| HTTP + rollback **inside a TryCatch** | **still 503. TryCatch does NOT catch it.** Terminate isn't an exception |
| MQ + commit | message consumed (input depth 0) |
| MQ + rollback | message backed out → backout queue (BIP2648E), via `BOQNAME`/`BOTHRESH` |

- `reason` didn't appear in the HTTP response, its headers, or the console log.
- Use Terminate for "stop here, deliberately". Use Throw when you want an error handler to run.

## ResetContentDescriptor: re-parse the body in another domain

Example: HTTPInput as `BLOB` → RCD `resetMessageDomain="true" messageDomain="JSON"` → Compute reads
`InputRoot.JSON.Data.name` (`FIELDNAME(InputBody)` = `JSON`).
- Each `reset*` flag must be `true` for its value to apply.
- **`validateTiming="immediate"` is what makes the `failure` terminal useful.** With it, broken JSON
  goes to `failure` (our handler returns 400). With the default (on-demand) the RCD always succeeds.
  The parse error (BIP5705E) is raised later, by the first node that touches the body, and the client
  gets a 500.
- Other values: `complete` = parse the whole message up front.

## Validate: check domain / model / message

| Attribute | Notes |
|---|---|
| `domain` + `checkDomain="true"` | match on the body's parser domain |
| `set`/`checkSet`, `type`/`checkType` | message model and message name checks |
| `validateMaster` | `none` / `contentAndValue` / `content` / `inherit`: schema validation, needs a model |
| `validateFailureAction` | `userTrace` / `localError` / `exception` / `exceptionList` |

- Terminals are **`match`** and `failure` (there's no `out`).
- JSON body + `domain=JSON` → match (200). XML body (Compute parsed it as XMLNSC) → failure (415).
- **If `failure` is unwired, a mismatch throws** BIP4162E ("non-matching message has been rejected …
  Expected values: domain 'XMLNSC' …"), and the HTTP client gets a 500.
- Schema/content validation (`validateMaster`) isn't tested here: it needs a message model (XSD/DFDL/JSON schema).

## Smoke tests
```
runmqsc TEST_QM < control_queues.mqsc
curl -d '{"orderId":1}' -H 'Content-Type: application/json' :7800/control/throw            → 422 + exception JSON
curl ... /control/throw-raw          → 500 SOAP fault     curl ... /control/terminate-commit   → 204
curl ... /control/terminate-rollback → 503                curl ... /control/terminate-in-try   → 503
curl -d '{"name":"ace"}' /control/rcd → 200               curl -d '{"name":' /control/rcd       → 400
curl -d '{"name":' /control/rcd-deferred → 500 (error raised in the Compute, not RCD)
curl /control/validate (json) → 200 / (xml) → 415         curl /control/validate-unwired       → 500
echo '<Msg><Action>commit|rollback</Action></Msg>' | amqsput CTRL.TERM.IN TEST_QM
```
`mqsicreatebar -cleanBuild`: BIP0986I, no workspace errors.
