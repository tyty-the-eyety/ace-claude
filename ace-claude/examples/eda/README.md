# EDA node examples — Aggregation, Collector, Resequence (runtime-proven on ACE 13.0.2.2, 13.0.8.0 and 13.0.9.0)

Copy-ready flows for the three MQ-backed event-driven-architecture node families.
Read the matching `LEARNINGS.md` section ("EDA nodes") before mutating these —
each file encodes at least one non-obvious convention that is NOT in the XSD or
IBM docs, and getting them wrong produces deep Java/XPath errors, not clear
config messages.

> ℹ️ **Collector dynamic terminals: `terminalNodeID` is the BARE label.**
> An earlier version of `MQ_COLLECTOR_MF.msgflow` used
> `terminalNodeID="InTerminal.legA"` and failed to start on 13.0.8/13.0.9 with
> `BIP2248E: terminal 'legA' cannot be found` → BIP9320E. That was briefly
> mistaken for a product regression; it was a **latent authoring bug** — the
> `InTerminal.` prefix belongs only on the *connection*'s implicit addressing, not
> in the id, so the baked-in prefix produced `InTerminal.InTerminal.legA`.
> 13.0.2.2 tolerated it; 13.0.8/13.0.9 correctly reject it. The example now uses
> the bare form (`terminalNodeID="legA"`, `targetTerminalName="legA"`) and is
> runtime-proven on 13.0.9.0 (standalone and managed node). All three EDA families
> work on 13.0.2.2 / 13.0.8.0 / 13.0.9.0.

## Environment prerequisites (both mandatory, one-time)

1. `defaultQueueManager: '<QM>'` in the server's `server.conf.yaml` (or
   `overrides/`). Per-node MQEndpoint policies alone are NOT sufficient for
   these nodes — they store state "on the queue manager specified on the
   integration node" (BIP2685E without it).
2. The EDA system queues on that QM. Run the shipped script:
   `runmqsc <QM> < <ACE_INSTALL>/server/sample/wmq/iib_queues_create.mqsc`
   (or at minimum the `SYSTEM.BROKER.AGGR.*`, `SYSTEM.BROKER.SEQ.*`,
   `SYSTEM.BROKER.EDA.*`, `SYSTEM.BROKER.TIMEOUT.QUEUE` definitions).
   A manually created queue manager has none of these.

## MQ_RESEQUENCE_MF.msgflow
`MQInput → ReSequence → MQOutput`. Reorders messages by `$Body/Msg/SeqNum`.
- `startOfSequence="01"` / `endOfSequence="03"` — **mode-encoded**: first char
  0=literal, 1=predicate, 2=automatic; remainder is the value. `"1"` alone is
  predicate-mode-with-empty-XPath and crashes every message (BIP4390W).
- Smoke test: put SeqNum 3,1,2 → output queue holds 1,2,3.

## MQ_AGGREGATION_MF.msgflow + MQ_AGGREGATION_BACKEND_MF.msgflow (one app)
Classic async scatter/gather:
```
MQInput → AggregateControl ─out→ Tag → MQOutput(leg request, replyToQ, newMsgId=true) → AggregateRequest
                           ─out→ (second leg, same shape)
                           ─control→ AggregateReply.control
MQInput(leg reply queue) ×2 → AggregateReply.in → BuildCombined (Compute) → MQOutput
```
- **AggregateRequest sits AFTER the MQOutput** — it registers the pending reply
  from `LocalEnvironment.WrittenDestination` (BIP4428E if wired before).
- Replies must arrive via separate MQInput nodes; the backend must set
  `MQMD.CorrelId = request MQMD.MsgId` (see the BACKEND flow, which simulates
  two such responders).
- `AggregateReply` output is a `ComIbmAggregateReplyBody` tree (one folder per
  `folderName`, each a full message tree) with **no wire format** — always map
  it in a Compute (`BuildCombined`) before an output node.
- Aggregation policy attaches via `aggregateName="{proj}:policy"` on BOTH
  AggregateControl and AggregateReply.
- Smoke test: put `<Msg><OrderId>1001</OrderId></Msg>` → one combined message
  with both legs' results.

## MQ_COLLECTOR_MF.msgflow
`MQInput ×2 → Collector(dynamic terminals legA/legB, quantity 1 each) → Compute → MQOutput`,
with `catch`/`failure`/`expire` → a throwing Compute.
- Dynamic input terminals — **`terminalNodeID` is the BARE label, and the
  connection target is bare too**:
  `<inTerminals terminalNodeID="legA" dynamic="true" label="legA"/>` with
  `<connections ... targetTerminalName="legA"/>`. Do NOT write
  `terminalNodeID="InTerminal.legA"` — the `InTerminal.` prefix double-applies and
  13.0.8/13.0.9 reject it (`BIP2248E`, flow won't start). See the note at the top.
- Event handler table rows are **repeated elements named after the table**
  (same convention as Route's `filterTable`), with empty correlation columns for a
  simple count-based collection:
  `<eventHandlerPropertyTable terminal="legA" quantity="1" correlationPath="" correlationPattern=""/>`.
  The nested row-element form from the XSD parses to an empty table → NPE per
  message.
- **Set `collectionExpiry`** on the node (seconds, e.g. `60`) so a partial
  collection that never completes doesn't wait forever — it fires `expire` instead.
- Output tree is `InputRoot.Collection` (children: `CollectionName` + one
  folder per terminal label) — map it in a Compute before the output node.
- Collector policy attaches via `configurableService="{proj}:policy"`.
- Error/timeout handling (`MQ_COLLECTOR_MF_ThrowError.esql`): `catch`/`failure`
  carry an `InputExceptionList`; `expire` does not — detect the null and treat it
  as the timeout case, then `THROW USER EXCEPTION` so nothing is silently dropped.
- Smoke test (runtime-proven 13.0.9.0): put one message on each input queue → one
  combined message `<Combined><FromA/><FromB/><Folders>legA,legB</Folders></Combined>`.
