# Callable flows: Invoke, AsyncInvoke/AsyncResponse, Input/Reply (runtime-proven on ACE 13.0.9.0)

Workspace proof: two applications deployed to **one** standalone server, no switch server, no policy.
- `CALLABLE_TARGET_APP`: `PRICING_MF`, which has two callable endpoints: `pricing` (Compute → Reply) and `boom` (Throw).
- `CALLABLE_CLIENT_APP`: `CALL_MF`, which has one HTTP endpoint per behaviour, and `LOCAL_MF`, a callable flow in the caller's own app.

All tests ran on 2026-12-10. Both apps build clean with `mqsicreatebar -cleanBuild`.

## Wiring

| Node | Key attributes |
|---|---|
| `ComIbmCallableFlowInput` | `callableInputEndpoint="pricing"`, `messageDomainProperty="JSON"`. Terminals: out, failure, catch |
| `ComIbmCallableFlowReply` | no required attributes. Ends the callable flow and returns OutputRoot to the caller |
| `ComIbmCallableFlowInvoke` | `targetApplication="CALLABLE_TARGET_APP"`, `targetEndpointName="pricing"`, `requestTimeout` (s, default 120), `callPreference` (default `PreferLocalCalls`). Terminals: out, error, failure |
| `ComIbmCallableFlowAsyncInvoke` | as Invoke, plus `asyncResponseCorrelator="priceAsync"`. Its `out` fires as soon as the request is sent |
| `ComIbmCallableFlowAsyncResponse` | `asyncResponseCorrelator="priceAsync"` (must match). An input node in the same flow. Terminals: out, failure, catch |

`targetApplication` is required even when the target is in the **same** app (`/callable/local`).

## Results

| Endpoint | What it proves | Result |
|---|---|---|
| `/callable/sync` | Invoke → other app's flow → Reply | **200**, priced reply on `out` in ~5 ms |
| `/callable/local` | target flow in the caller's own app | **200** |
| `/callable/boom` | target flow throws (Throw 3010) | caller's **`failure`** terminal (not `error`). InputExceptionList holds the target's original UserException: 3010 with inserts `["Pricing engine exploded","PRICING_MF.explode"]` |
| `/callable/missing` | endpoint name not deployed | **`failure`** immediately (no timeout wait): BIP6406 "No matching flow and no remote link", inserts `[app, endpoint]` |
| `/callable/async` | AsyncInvoke `out` → HTTPReply 202; AsyncResponse → MQOutput | **202** at once, and the priced reply arrives on `CALL.ASYNC.OUT` |
| `/callable/async-reply` | HTTPInput → AsyncInvoke (no reply on that path); the **AsyncResponse** path ends in HTTPReply | **200** with the priced reply. The HTTP `RequestIdentifier` is restored at the response node |

## What crosses the call

| Data | Sync Invoke | AsyncInvoke → AsyncResponse |
|---|---|---|
| Message body | to the target, and the Reply's body comes back | same |
| `LocalEnvironment` (e.g. `Variables.CallerHint`) | **reaches the target** | not restored at the response node, except `Destination.HTTP.RequestIdentifier`, so an HTTPReply after AsyncResponse works |
| `Environment` | **not** seen by the target. Target changes do **not** come back | not restored |
| `Environment.CallableFlow.UserContext` | n/a | **restored at AsyncResponse** (the documented way to carry state). The target never sees it |

The `error` terminal never fired in any test. A target exception and a missing endpoint both route to
`failure`, so wire `failure` on every Invoke.

## Not tested

- Remote calls (`callPreference` Remote*/switch server or App Connect on Cloud).
- `requestTimeout` expiry with a slow target.
- AsyncInvoke's `AddRequestToGroup` (see `examples/group/`).

## Smoke test

```bash
runmqsc TEST_QM < callable_queues.mqsc
H=http://localhost:7800/callable
for p in sync local boom missing async async-reply; do
  curl -s -w '  [%{http_code}]\n' -H 'Content-Type: application/json' -d '{"sku":"A1","qty":4}' $H/$p
done
/opt/mqm/samp/bin/amqsget CALL.ASYNC.OUT TEST_QM
```
