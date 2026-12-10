# IBM ACE Development — Claude Instructions

## Before any ACE task
Read `ace-claude/SKILL.md` in full before creating or modifying any msgflow, ESQL, Java, or Map artifact.

**Then copy from a runtime-verified artifact rather than assembling node XML from prose.** The projects in `demo-apps/` and the per-capability folders under `ace-claude/examples/` were deployed to a real ACE **13.0.2.2** server, driven with real messages, and validated in the ACE Toolkit (`mqsicreatebar -cleanBuild`, zero problems). Where SKILL.md and one of those artifacts disagree, the artifact is right — fix SKILL.md.

**Always read `ace-claude/LEARNINGS.md`** for the node family you are about to use. It records the gotchas that only surface at runtime or in the Toolkit: undocumented XML encodings, mandatory properties with no usable default, and cases where a flow packages, deploys and runs while still being wrong.

Do not trust arbitrary older workspace flows — but the `demo-apps/` and `examples/` artifacts named here are verified and should be copied, including their `xmlns:` declarations.

Read the relevant example file from `ace-claude/examples/` before creating artifacts of that type:
- `ace-claude/examples/mq_nodes.msgflow` — MQ Input/Output nodes
- `ace-claude/examples/http_nodes.msgflow` — HTTP Input, WSRequest, WSReply
- `ace-claude/examples/subflow_terminals.subflow` — subflow boundary terminal xmi:ids
- `ace-claude/examples/esql_patterns.esql` — DECLARE order, loops, datetime, error handlers, namespace mapping
- `ace-claude/examples/policy/` — 13 verified policies (`POLICY_PROJECT_TEMPLATE/`), the matching attachment flows (`flows/`), and WLM-override/proxy tools (`tools/`); read `README.md` + `flows/README.md`, and `ace-claude/PolicyProject.md`
- `ace-claude/examples/dfdl/` — verified DFDL app (`DFDL_APP_TEMPLATE/`: schema + parse flow + write flow + test payload); read `README.md` there and `ace-claude/DFDL.md`
- `ace-claude/examples/eda/` — runtime-proven Aggregation/Collector/Resequence flows (mode-encoded Resequence start/end, MQOutput→AggregateRequest order, Collector dynamic terminals + repeated-element table rows); read `README.md` there and the LEARNINGS.md "EDA nodes" section BEFORE using these node types
- `ace-claude/examples/odbc/` — runtime-proven ESQL→ODBC PostgreSQL app (PASSTHRU SELECT/INSERT+RETURNING); read `ace-claude/ODBC.md` (step-by-step enablement runbook) + the example `README.md` before any ESQL database work
- `ace-claude/examples/jdbc/` — runtime-proven JavaCompute→JDBC PostgreSQL app (JDBCProviders policy, vault jdbc credential, ibmint-compiled Java project); read `ace-claude/JDBC.md` (runbook) before any JavaCompute or DB-node work
- `ace-claude/examples/dbnode/` — runtime-proven DatabaseRetrieve (built-in JDBC lookup) app; its msgflow grid encoding is entirely undocumented — read `examples/dbnode/README.md` rules 1-6 BEFORE authoring any Database* node
- `ace-claude/examples/unittest/` — worked test classes (NodeSpy, NodeStub, async pairs, self-deploy). **For testing work read `ace-claude/Testing.md` first** — it holds the harness model and all the rules; the examples README only indexes the files
- `ace-claude/examples/s3/` — runtime-proven Amazon S3 connector (6 actions; both `<filter>` forms — `queryProperties limit=` for retrieve, `filterElementObject type="where"` + `[[$Environment/x]]` for delete/upsert); read its `README.md` and `ace-claude/AmazonS3.md` before any connector work
- `ace-claude/examples/callable/` — runtime-proven callable flows (sync, same-app, async); read its `README.md` first — target exceptions and missing endpoints come out on Invoke's `failure` (not `error`), `Environment` does not cross a sync call (LocalEnvironment does), async state goes in `Environment.CallableFlow.UserContext`
- `ace-claude/examples/filescan/` — runtime-proven FileExists + FileIterator; read its `README.md` first — FileExists is an INPUT node that sends metadata only (no content), FileIterator sets `LocalEnvironment.Destination.File` so FileRead needs no ESQL, and `deleteFileAction=never` blocks the directory unless the flow deletes/moves each file
- `ace-claude/examples/dbfamily/` — runtime-proven Database, DatabaseInput and DatabaseRoute vs Postgres; read its `README.md` first — Database node = `CREATE DATABASE MODULE` (message passes through unchanged), DatabaseInput = `CREATE DATABASEEVENT MODULE` with ReadEvents/BuildMessage/EndEvent/HandleDatabaseError and `Key`+`Usr` per event, DatabaseRoute filters on `$<table>_<column>` to dynamic terminals; DataInsert/Update/Delete need a graphical map (ibmint crashes on ESQL) — use a Database node
- `ace-claude/examples/logging/` — runtime-proven Log4j and Log nodes; read its `README.md` first — Log4j needs `ResourceManagers.Log4jManager.configFile`, its `logText` only resolves `$Environment...$` (not `$Root...$`) and a set `Environment.Variables.Log4j.LogText` overrides every node's own text; the Log node writes to the activity log (BIP10205E/BIP10206I), not the console, and has no warning level
- `ace-claude/examples/control/` — runtime-proven Throw, Terminate, Validate, ResetContentDescriptor; read its `README.md` first — Throw's `messageText` arrives as `Insert[1]` (not `Text`), Terminate rollback is NOT caught by TryCatch, RCD's failure terminal only fires with `validateTiming="immediate"`, Validate's terminals are `match`/`failure` and an unwired failure throws
- `ace-claude/examples/group/` — runtime-proven GroupScatter/GroupGather/GroupComplete fan-out over MQ (completed, timed-out and late-reply paths); read its `README.md` before using Group nodes — the request node joins the group (`AddRequestToGroup` + `GroupRequestFolderName`), the responder must set `CorrelId = MsgId`, output trees have no wire format, and MQOutput `replyToQ` is ignored unless `request="true"`
- `ace-claude/examples/timer/` — runtime-proven Scheduler (interval + cron), automatic TimeoutNotification, and the TimeoutControl set/cancel + controlled-replay pair; read its `README.md` and `ace-claude/Timer.md` BEFORE using any timer node — `scheduleType` is `interval` not `repeatInterval`, the cron dialect is literals-only, a stored message with no `MQMD` is silently lost, and the Timer policy's `queuePrefix` is an INFIX (`SYSTEM.BROKER.TIMEOUT.<prefix>.QUEUE`, auto-created by ACE) that attaches only to the two timeout nodes, never the Scheduler
- `ace-claude/examples/routing/` — runtime-proven Route (HTTP + MQ), Filter, RouteToLabel + Label, and FlowOrder flows; read its `README.md` before using any routing node — a Filter's ESQL is a `FILTER MODULE` using `Root` NOT `InputRoot` (an `InputRoot` there fails at deploy and stops the whole application), and RouteToLabel reads an undocumented `LocalEnvironment.Destination.RouterList.DestinationData[n].labelName` list
- `ace-claude/examples/rest/` — runtime-proven REST Request and RESTAsyncRequest/Response flows against the Swagger Petstore; read its `README.md` and `ace-claude/REST.md` before using any REST node — they are **spec-driven, not URL-driven** (`definitionFile` + `operationName` mandatory, no URL in the flow), parameters are a repeated child element `<parameters name= type= expression=/>` and NOT the XSD's nested row form, and `RESTAsyncResponse` is an input node paired by correlator so a correct async pair looks disconnected
- `ace-claude/examples/slack/` — runtime-proven Slack connector flows (private-channel retrieve + send message); read its `README.md` and `ace-claude/Slack.md` before ANY connector work, not just Slack — three of its findings are connector-wide: `OutTerminal.noData` must be wired on every retrieve or an empty result set becomes a 404, a `CREATE` needs its `gen/*.request.schema.json` to exist, and `OBJECT_NAME` is a mandatory parent discriminator in the request body
- `ace-claude/examples/kafka/` — runtime-proven Kafka producer/consumer/read (connector-family nodes, PLAINTEXT and SASL); read its `README.md` before any Kafka work

Read `ace-claude/Testing.md` when — and only when — the task involves flow unit tests: writing or debugging a Test Project, a JUnit test class, `testproject.descriptor`, or a test classpath. It is NOT needed for authoring msgflow/ESQL/Java/map artifacts, so do not load it for ordinary flow work.

Read `ace-claude/IntegrationServer.md` when a task involves starting, testing, or stopping an integration server (spinning up a server, running a BAR live, smoke-testing a flow, ephemeral test runs, vault keys, port selection).

## Standing rules
- Do not add error handling (TryCatch, catch terminals, failure paths) unless explicitly requested
- Do not set `computeMode` on a Compute node unless the ESQL touches `OutputLocalEnvironment` or `OutputDestination` — and when it does, the value is `destinationAndMessage` (or `destination`): there is no `localEnvironment*` literal, and an invalid one is accepted silently by both `ibmint` and the runtime, which then drops the LocalEnvironment
- Use `messageDomainProperty=` on MQ Input nodes — never `messageDomain=`
- Every WSRequest node must have `httpVersion="1.1"`, `protocol="TLS"`, and `messageDomainProperty=` — the runtime does not enforce these, so verify by reading the msgflow, never by smoke-testing alone
- File Input / File Output directories must be ABSOLUTE paths — relative paths fail at startup with BIP3333E
- A Compute node that sets `OutputLocalEnvironment.Destination.File.Name` must have `computeMode="destinationAndMessage"`, and must read the source filename from `InputLocalEnvironment.File.Name` (never `ComIbmFileInput.Response.FileName` — it silently resolves to NULL)
- Connector nodes (`com_ibm_connector_*`, `ComIbmApplicationConnector*`) must have BOTH the right `xmi:type` and the right `xmlns:` URI — the URI is NOT always the prefix repeated (Kafka uses a slash path, e.g. `com/ibm/connector/kafka/ComIbmOutput.msgnode`). A wrong URI packages, deploys and RUNS while the Toolkit reports "Message node ... cannot be located". Copy both lines from `examples/`
- Validate with `mqsicreatebar -data <ws> -a <APP> -cleanBuild` as well as `ibmint package`; read the verdict from the `Problem N: Resource - /PROJECT/...` lines, not the log tail, and note no BAR is written if ANY project in the workspace has errors — when unrelated projects are already broken, copy the one project into an empty directory and run `mqsicreatebar -data <thatdir>` against it to get a clean verdict
  - `mqsicreatebar` is the **Eclipse/Toolkit** compiler, so it needs a GUI toolkit even in batch: on a headless/CI/minimal box it fails with `BIP0965E` / "SWT could not be loaded". Install GTK3 + a virtual display (`xvfb libgtk-3-0t64 libxtst6 libxrender1`) and run it under `xvfb-run -a mqsicreatebar ...`. `ibmint package` has no such dependency — prefer it, and only reach for `mqsicreatebar` for the Toolkit-parser cross-check (it catches ESQL errors `ibmint` lets through, e.g. reserved-word identifiers)
- **Add `-deployAsSource` to `mqsicreatebar` for any app containing connector nodes** (`com_ibm_connector_*`, `ComIbmApplicationConnector*`). They cannot be compiled to CMF, and without the flag the build reports ZERO `Problem N:` lines yet writes a BAR holding only `META-INF` — a silent failure. The real message is buried in the log: "cannot be added as CMF. You cannot use the compile and in-line resource option". Always confirm the BAR actually contains `<APP>.appzip`
- Never use `out` or `in` as ESQL variable or parameter names — they are reserved words
- Datetime format strings must use `HH` (24-hour) — never `hh` (12-hour)
- `DECLARE systemEnv EXTERNAL` (or any EXTERNAL) is app-scoped — one declaration per application is sufficient
- OutputRoot REFERENCE declarations must come after the output path is created (via SET or CREATE LASTCHILD)
- InputRoot references and simple variables (CHARACTER, INTEGER etc.) declare at the top before any SET

## Code reviews
When asked to review an ACE application, produce a `REVIEW.md` in the application folder. Report per flow in point form. Suggest fixes — do not apply them unless asked.


## Autonomous ACE BAR build & verification loop
 
You build and verify ACE artifacts yourself. Do not stop to ask the human to
check a flow — package it, deploy it, and read the result. The human QAs only at
the end, for optimisation, not correctness.
 
### Definition of done (state this to yourself before starting any task)
A task is DONE only when:
1. The BAR packages with a clean exit code (no `BIP....E` errors), AND
2. It deploys to the dev integration server without error, AND
3. The smoke test for the flow returns the expected output.
If you cannot reach all three after the attempt cap below, STOP and write a
failure report. Do not keep editing blindly.
 
### Environment

> **TEMPLATE — set these for your own environment before using this file.**
> The values below are the placeholders/examples this skill was developed
> against. Replace the paths, vault key, queue-manager name, DSN, and version
> numbers to match your install, then delete this note. Everything else in this
> file (the loop, the reading rules, the guardrails) is environment-independent.

- ACE install / profile:  `. <ACE_INSTALL>/server/bin/mqsiprofile`  (example: `/opt/IBM/ace-13.0.2.2/...`)
- Source workspace:       `/path/to/workspace`
- BAR output dir:         `/path/to/workspace/bars`
- Dev server name:        `dev`
- Dev server work dir:    `/path/to/dev-server`  — keep it OUTSIDE the source workspace: `ibmint package --input-path` scans every directory under the input path, and a deployed policy project in `run/` (identified by its `policy.descriptor`) collides with its own source project (`duplicate entry` → BIP8081E)
- Dev server vault key:   `--vault-key <VAULT_KEY>`  (example: `devVaultKey123` — a throwaway key for a local test vault/IntegrationServer only, never for real credentials) — if the work dir contains a vault, the server will NOT start without this flag
- ODBC (DB flows):        `export ODBCINI=/path/to/dev-server/odbc.ini` before starting the server — DSN `<DSN>` → your database (vault credential of the same name); see `ODBC.md`
- Local MQ:               queue manager `<QUEUE_MANAGER>` (example: `TEST_QM`; MQ at `/opt/mqm`, not on PATH; manual start: `sg mqm -c "/opt/mqm/bin/strmqm <QUEUE_MANAGER>"`)
- (optional) admin host:  `https://localhost:7600`  — admin REST API is **HTTPS** (`curl -sk`)
Operate ONLY inside your own workspace and dev integration server.
Never touch other servers or anything outside `/path/to/workspace`.
 
### The loop
 
```bash
# 0. Source the profile once per session (commands are not on PATH otherwise)
. /opt/IBM/ace-13.0.2.2/server/bin/mqsiprofile
 
# 1. Package — this COMPILES and VALIDATES the flow + ESQL.
#    A malformed msgflow or broken ESQL fails here. Capture all output.
ibmint package \
  --input-path /path/to/workspace \
  --output-bar-file /path/to/workspace/bars/<APP>.bar \
  --project <APP> \
  2>&1 | tee /path/to/workspace/bars/build-<APP>.log
echo "exit=${PIPESTATUS[0]}"
 
# 2. Deploy into the dev server work dir (headless, toolkit-independent)
#    Always use ibmint deploy --output-work-directory, NOT the admin REST API.
#    The server reads its work dir on startup, so deploy-then-start means
#    everything is available immediately with no extra step.
#    Reserve POST /apiv2/deploy for live updates to a running long-lived server.
ibmint deploy \
  --input-bar-file /path/to/workspace/bars/<APP>.bar \
  --output-work-directory /path/to/dev-server \
  2>&1 | tee -a /path/to/workspace/bars/build-<APP>.log
 
# 3. Smoke test — e.g. HTTP input node:
curl -s -m 10 http://localhost:<PORT>/<endpoint> -d '<test payload>'
# or MQ-driven: put a canonical message, read the reply queue, diff vs expected.
```
 
> Confirm exact `ibmint` flags against your own ACE 12 vs 13 installs — syntax
> drifts slightly between versions. The loop structure does not.
 
### Reading the output (this is the part you must get right)
- **Exit code first.** Non-zero on the package step = build failed, full stop.
- **Grep the log for BIP codes.** `BIP....E` = error, must fix. `BIP....W` =
  warning, note it in the QA trail but do not block on it.
- **No matching BIP error but non-zero exit?** Re-read the raw stderr — it's
  usually a missing dependency project, an unresolved schema, or a bad path.
- Keep the full `build-<APP>.log`; never summarise away the original error text.
### Attempt cap (do not burn the session in a loop)
Max **5** fix attempts per task. After the 5th failed attempt, STOP and write
`<WORKSPACE_PATH>/FAILURE-<APP>.md` containing: the final command, the exit code,
the relevant BIP lines, what you changed each attempt, and your best hypothesis
for the human. Then end the task.
 
### QA trail you must leave (so human review is fast)
On every successful build, maintain these in the workspace root:
- `BUILD-LOG.md` — one line per build: timestamp, app, result, BIP warnings.
- `CHANGES.md` — what you edited and why, grouped by task.
- `OPTIMISATION-CANDIDATES.md` — anything you did purely to get it green that
  you suspect is not the clean/idiomatic way (hardcoded values, broad
  exception handling, default DFDL settings, copied boilerplate). This is the
  human's QA worklist — be honest and specific here.
### Self-extension
When you get a NEW artifact type building and deploying clean for the first time
(a policy, a DFDL schema, an S3 request node, etc.):
1. Save a minimal working reproduction into `examples/<type>/`.
2. Append the non-obvious gotchas to `LEARNINGS.md` (one short entry).
Prefer copying and mutating these examples over authoring artifact XML from
scratch — it is far more reliable.
### Guardrails
- Dev server only. Never deploy to any other integration node.
- Never delete source projects; build into `bars/`, deploy into the work dir.
- If the same BIP error recurs across 3 different tasks, add it to `LEARNINGS.md`
  with the fix so you stop rediscovering it.
