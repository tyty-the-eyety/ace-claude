# Group nodes: GroupScatter / GroupGather / GroupComplete (runtime-proven on ACE 13.0.9.0)

Fan out several requests, gather the replies, and get one message when every reply is in,
or when the group times out. It's the newer alternative to Aggregation: there's no
AggregateRequest node and no Aggregation policy, and the request node registers itself.

Workspace proof: `GROUP_APP` (two flows, one app), MQ `TEST_QM`, standalone server.

```
GROUP_MF
  MQInput GROUP.IN → GroupScatter(OrderGroup) ─out→ fan_out_requests (Compute, PROPAGATE ×2)
                        ├─out → MQOutput GROUP.LEGA.REQUEST  (request=true, replyToQ, AddRequestToGroup, folder LegA)
                        └─out1→ MQOutput GROUP.LEGB.REQUEST  (request=true, replyToQ, AddRequestToGroup, folder LegB)
  MQInput GROUP.REPLY → GroupGather(OrderGroup)            (out left unwired: that's fine)
  GroupComplete(OrderGroup) ─out→ build_combined → GROUP.OUT
                            ─timeout→ build_timeout_report → GROUP.TIMEOUT
                            ─unknown→ build_late_reply     → GROUP.TIMEOUT
GROUP_BACKEND_MF
  MQInput GROUP.LEGA/B.REQUEST → echo_with_result (CorrelId = MsgId) → MQReply
```

## How it fits together

- **GroupScatter** opens a group and propagates the input message from `out`. Every request
  sent *during that propagation* by a node with `AddRequestToGroup="true"` joins the group.
  When `out` returns, the group is committed (BIP log: "committed … N requests"). An unhandled
  exception downstream of `out` discards the group.
- **Request nodes that can join a group** (they all have `AddRequestToGroup`,
  `GroupRequestFolderName`, `GroupRequestTimeout`): MQOutput, HTTPAsyncRequest,
  RESTAsyncRequest, SOAPAsyncRequest, CallableFlowAsyncInvoke. The folder name is the key the
  reply appears under in the completed group.
- **GroupGather** matches replies to the group. For MQ it uses
  `Properties.ReplyIdentifier` (= reply `MQMD.CorrelId`) and `ReplyProtocol='MQ'`, so the
  responder **must set `CorrelId = request MsgId`**. Its `out` terminal is optional. When it's
  wired, the reply is propagated with `LocalEnvironment.WrittenDestination.GroupGather.{GroupId,
  GroupName, Reply.{ReplyId, FolderName, …}}`.
- **GroupComplete** has no input terminal. It starts the thread that emits finished groups. All three
  nodes are tied together only by the same `GroupName`, and they live in one flow.
- Group state is held in memory. No MQ system queues or policy are needed for the Group nodes
  themselves (MQ is only the transport in this example). The `Group` switch in
  `server.components.yaml` must not be `false` if the server is optimised.

## Output trees (no wire format: always map in a Compute)

`out` (all replies in):
```
InputRoot.ComIbmGroupCompleteNode.Group
  .GroupProperties.{GroupId, GroupName, GroupCreationTime, GroupCommitTime,
                    GroupCompleteTime, GroupOutputTime, GroupStatus='Completed'}
  .Replies.<FolderName>.{ReplyId, RequestSendTime, ReplyReceiptTime,
                         Reply.Root.{MQMD, XMLNSC …}}      ← full reply tree under Reply.Root
```
`timeout` (`GroupTimeout` seconds after creation): same shape, `GroupStatus='TimedOut'`,
`GroupTimeoutTime`, and the legs that never replied under
`Group.OutstandingReplies.<FolderName>.{ReplyId, RequestSendTime}` (`Replies` is empty if none
came back).

`unknown`: a reply GroupGather couldn't match (here, a late reply for a group that had already timed
out). It's held for `UnknownMessageTimeout` seconds in case a group that matches is committed later,
then emitted as
`InputRoot.ComIbmGroupCompleteNode.UnknownMessage.{ReplyId, GroupName, MessageReceiptTime,
MessageTimeoutTime, MessageOutputTime, Reply.Root…}`.

## Properties (attribute names exactly as in the .msgnode; note the capitalisation)

| Node | Attributes |
|---|---|
| GroupScatter | `GroupName`, `GroupTimeout` (secs, default 5) |
| GroupGather | `GroupName`, `UnknownMessageTimeout` (secs, default 5) |
| GroupComplete | `GroupName` |
| MQOutput etc. | `AddRequestToGroup="true"`, `GroupRequestFolderName`, `GroupRequestTimeout` |

## Gotcha found on the way: MQOutput `replyToQ` needs `request="true"`

MQOutput's `replyToQ` is **silently ignored unless `request="true"`** is also set. That property sets
`MsgType=REQUEST` and fills `MQMD.ReplyToQ`. Without it, an `MQReply` responder fails with
`BIP2642E ReplyToQ name not specified`. And setting `MQMD.MsgType = MQMT_REQUEST` yourself in
ESQL, without a ReplyToQ, makes the put fail with MQRC 2027 (`MQRC_MISSING_REPLY_TO_Q`).

## Smoke tests (all passed 2026-12-09, 0 BIP errors)

```
runmqsc TEST_QM < group_queues.mqsc
echo '<Msg><OrderId>5001</OrderId></Msg>' | amqsput GROUP.IN TEST_QM
# GROUP.OUT: <Combined><Status>Completed</Status><OrderId>5001</OrderId>
#            <Leg><Folder>LegA</Folder><Result>ResultA</Result></Leg><Leg>…LegB…ResultB…</Leg></Combined>
```
- **Burst**: 3 orders back to back → 3 correct combined messages, no mixing between groups.
- **Timeout**: stop `GROUP_BACKEND_MF` (`POST /apiv2/applications/GROUP_APP/messageflows/GROUP_BACKEND_MF/stop`),
  put an order and wait 10 s → `GROUP.TIMEOUT`: `<GroupTimedOut>…<Missing>LegA</Missing><Missing>LegB</Missing>`.
- **Late replies**: restart the backend; the two late replies wait 10 s and then come out of
  `unknown` → two `<LateReply><OrderId>5002</OrderId><Leg>A|B</Leg></LateReply>`.
- `mqsicreatebar -cleanBuild`: BIP0986I, no workspace errors.

Not yet tested: a partial timeout (one leg replies, one doesn't) and a group made of mixed transports
(for example MQ plus HTTPAsyncRequest). Both should follow from the above.
