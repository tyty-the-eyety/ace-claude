# ACE Artifact Review Checklist

Run through this checklist before returning any generated ACE artifact.
Two phases: **before you start** (catches mistakes before they propagate) and **before you respond** (catches mistakes you just made).

---

## Phase 1 — Before creating

- [ ] Read the relevant section of `SKILL.md` for the node/project type you are about to use
- [ ] Read the `LEARNINGS.md` section for that node family — non-obvious encodings and failure modes live there, not in the main reference
- [ ] Verify the exact `xmi:type` AND its `xmlns:` URI from a runtime-proven file in `demo-apps/` or `examples/` — do NOT derive from the node type name alone
- [ ] For a new project: confirm the required natures and required files for that project type (`Projects.md`)
- [ ] **Copy a working file and adapt it.** Do not assemble msgflow XML from scratch.

---

## Phase 2 — Before responding

### Project scaffold

- [ ] Correct project type was created (Application / REST API / Shared Library / Static Library / Policy)
- [ ] All required scaffold files are present — actually created as files, not just described in prose:
  - Application: `.project`, `application.descriptor`, `.settings/org.eclipse.core.resources.prefs`
  - Policy: `.project`, `policy.descriptor`, `.settings/org.eclipse.core.resources.prefs`
  - REST API: `.project`, `restapi.descriptor`, OpenAPI spec, `gen/<Name>.msgflow`, `.settings/org.eclipse.core.resources.prefs`
- [ ] Application `.project` has **exactly 2 natures**: `applicationNature` and `messageBrokerProjectNature` — no extras
- [ ] `.settings/org.eclipse.core.resources.prefs` contains the literal string `encoding/<project>=UTF-8` (angle brackets included — do NOT replace `<project>` with the project name)

### Message flow nodes

- [ ] Every node's `xmi:type` was taken from the authoritative table or a runtime-proven file — not guessed
- [ ] HTTP Input uses `ComIbmWSInput.msgnode`, HTTP Reply uses `ComIbmWSReply.msgnode` — **NOT** `ComIbmHTTPInput` / `ComIbmHTTPReply` (those do not exist)
- [ ] Every node type used in the flow has a matching `xmlns:<type>="<type>"` attribute on the `<ecore:EPackage>` root
- [ ] Node `<translation>` elements use `xmi:type="utility:ConstantString"` with a `string=` attribute — not `key=` or `value=`
- [ ] None of the namespace URIs contain `hpai81` — those are invalid and will break Toolkit parsing

### Node labels

- [ ] MQ nodes: label = queue name (e.g. `INPUT.QUEUE`)
- [ ] HTTP Input: label = URL path suffix (e.g. `/api/v1/orders`)
- [ ] HTTP Request: label = full target URL
- [ ] Route: label follows `route_<description>` pattern
- [ ] Compute: label is descriptive snake_case verb (e.g. `map_to_canonical`) — never the generic `Compute`
- [ ] Subflow Input label: `in`; Subflow Output label: `out`
- [ ] Every node label is unique within the flow **across node types** (a Compute and a JavaCompute can't share a name) — two MQOutputs to the same queue need a suffix
- [ ] Label-node `labelName`s are unique, including across copies of a subflow embedded more than once
- [ ] No spaces, special characters or environment suffixes (`_DEV`, `_PROD`) in flow/app/library names — environment differences go in config or BAR overrides
- [ ] Project, schema and file names kept short — an ESQL or map path over 256 characters on Windows means the compiled flow isn't produced and can't be deployed

### Compute node

- [ ] `computeExpression` is set and points to the correct ESQL module (`esql://routine/#ModuleName.Main`)
- [ ] `computeMode` is set **only** if the ESQL touches `OutputLocalEnvironment` or `OutputDestination` — omit it otherwise
- [ ] If the ESQL sets `OutputLocalEnvironment.Destination.File.Name`, `computeMode="destinationAndMessage"`
- [ ] The upstream Input node's `messageDomainProperty` matches what the ESQL reads: `InputRoot.XMLNSC.*` → `XMLNSC`, `InputRoot.JSON.Data` → `JSON`. Missing/mismatched = the tree is empty at runtime with no error (BLOB/no parser)

### HTTP Request (WSRequest) node

- [ ] `httpVersion="1.1"`
- [ ] `protocol="TLS"` (or `"HTTP"` if not TLS, but TLS is the default for external calls)
- [ ] `messageDomainProperty=` present — **not** `responseDomainProperty=` (wrong attribute, silently ignored)

### MQ Output node

- [ ] If `replyToQ` is set, `request="true"` is set too — otherwise `replyToQ` is silently ignored (responder gets BIP2642E)

### MQ Input node

- [ ] `messageDomainProperty=` used to set the parse domain — **not** `messageDomain=` (deprecated, silently ignored at runtime)

### File nodes

- [ ] `inputDirectory` / `outputDirectory` is an **absolute** path — relative paths fail at startup with `BIP3333E`
- [ ] File Output filename via LocalEnvironment: source is `InputLocalEnvironment.File.Name` — never `ComIbmFileInput.Response.FileName` (silently resolves to NULL)

### ApplicationConnector nodes

- [ ] `schemaPrefix` attribute set
- [ ] `policyUrl` attribute set
- [ ] Empty `gen/` schema files created (the connector requires them at deploy time)
- [ ] Connector doc read for this connector type: allowed operations, filter element shape, policy structure, noData terminal wiring

### Connectors with Input nodes

- [ ] A separate `*event` connector policy file is present (Input nodes use a different policy section from Request nodes)

### ESQL

- [ ] No cross-domain tree assignment: `SET OutputRoot.JSON.Data = InputRoot.XMLNSC.*` — this duplicates keys for repeated elements; build the output field by field
- [ ] Every element that can repeat has been identified before writing code — no scalar write to a path that can have multiple siblings
- [ ] JSON arrays: `CREATE FIELD OutputRoot.JSON.Data.items IDENTITY (JSON.Array)` before populating
- [ ] JSON array items: `CREATE LASTCHILD OF OutputRoot.JSON.Data.items TYPE Name NAME 'Item'` before setting fields on it — prefer `TYPE Name` over `TYPE JSON.Object` (the Toolkit warns on `JSON.Object` in some contexts)
- [ ] No `OutputRoot.Properties.MessageDomain` (or any `Properties.<X>` not in the real field list) — there is no MessageDomain field in `Properties`; the output domain is set only by the parser folder created under `OutputRoot` (Toolkit warns). Carry properties with `SET OutputRoot.Properties = InputRoot.Properties;`
- [ ] Repeating-element loops over **namespace-qualified** elements use `MOVE ref NEXTSIBLING NAMESPACE ns NAME 'X'` — without `NAMESPACE` the loop stops after the first element
- [ ] Scalar reads from XMLNSC tree use `FIELDVALUE()` — bare path navigation returns a reference, not a scalar value
- [ ] Output JSON domain created with `CREATE LASTCHILD OF OutputRoot DOMAIN 'JSON' NAME 'JSON'` + `CREATE FIELD OutputRoot.JSON.Data` — not `SET OutputRoot.JSON.Data = NULL`
- [ ] `CREATE OUTPUTROOT DOMAIN(...)` does not appear — this syntax does not exist in ACE ESQL
- [ ] No call to `RANDOM()` — the built-in is `RAND()`
- [ ] No ESQL variable or parameter named `out` or `in` (reserved words — cause compile errors or silent corruption)
- [ ] Datetime format strings use `HH` (24-hour), never `hh` (12-hour)
- [ ] Any module that `PROPAGATE`s ends that path with `RETURN FALSE` (no duplicate message to `out`)
- [ ] Not both `CopyMessageHeaders()` and `CopyEntireMessage()` called in the same module
- [ ] `SHARED` / `EXTERNAL` variables declared at module or schema scope; `SHARED` updates inside `BEGIN ATOMIC`
- [ ] Database access uses native ESQL `SELECT`/`INSERT`/`UPDATE`/`DELETE` unless ESQL can't express it; any `PASSTHRU` uses `?` placeholders
- [ ] `InputRoot.*[<]` used (current syntax), not `InputRoot.*[LAST]` (deprecated)
- [ ] No `CARDINALITY` call inside a loop body — compute once into a variable before the loop
- [ ] No index notation (`Item[i]`) inside a loop — use `REFERENCE + MOVE NEXTSIBLING` or `FOR...AS...[] DO`
- [ ] InputRoot REFERENCE and simple variable `DECLARE`s are at the top of the `BEGIN...END` block; OutputRoot REFERENCE `DECLARE`s come *after* the output path has been created

### Simplicity

- [ ] The flow uses the minimum number of nodes to satisfy the request — no extra Compute nodes, routing, or transformation unless explicitly asked for
- [ ] No TryCatch nodes or failure terminal wiring unless the user explicitly asked for error handling
- [ ] A direct wire from Input to Reply is correct for pass-through / echo flows — do not add a Compute node to justify ESQL

### Final response

- [ ] Import guidance printed if any new Application project was created: *"File → Import → Existing Projects into Workspace"*
- [ ] Response includes a concise summary of what was created and what the user still needs to do (deploy, set policies, create queues, etc.)
- [ ] Any ACE version-specific assumption (e.g. "this was verified on 13.0.2.2") is stated clearly if not already confirmed by the user
