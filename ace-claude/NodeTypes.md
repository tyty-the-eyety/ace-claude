# ACE Node Type Extended Reference

Extended guidance that supplements the node type table in `SKILL.md`. Read this file when:
- You need to look up an unknown node property name via the ACE XSD files
- You are placing an `.esql` file in a broker schema subdirectory
- A subflow resides inside a shared library broker schema

**Source:** XSD lookup workflow and broker schema guidance from IBM ace-flowpilot. Node table is runtime-verified on ACE 13.0.2.2.

---

## Finding Unknown Node Property Names via the ACE XSD Files

When a node property name is unclear (the UI label doesn't obviously map to an XML attribute name), use the two XSD files shipped with ACE:

**XSD locations on Linux:**
```
<ACE_INSTALL>/common/schemas/MessageFlow/MessageFlow.xsd
<ACE_INSTALL>/common/schemas/MessageFlow/MessageFlowUI.xsd
```
On this machine: `/opt/IBM/ace-13.0.2.2/common/schemas/MessageFlow/`

**Lookup procedure (4 steps):**

1. **Search `MessageFlowUI.xsd`** for the UI label text (e.g. `"Generate default HTTP headers from input"`)
2. **Extract the property ID** from the matching `<xsd:attribute id="...">` element (e.g. `id="Property.generateDefaultHttpHeaders"`)
3. **Search `MessageFlow.xsd`** for that property ID to find the actual XML attribute name and type
4. **Note the type and default** — `type="xsd:boolean"`, `default="true"` etc., so you can set the correct value

**Example:**
- Lookup goal: Set "Generate default HTTP headers from input" to `false`
- `MessageFlowUI.xsd` → `<xsd:attribute id="Property.generateDefaultHttpHeaders" ...>`
- `MessageFlow.xsd` → `<xsd:attribute id="Property.generateDefaultHttpHeaders" name="generateDefaultHttpHeaders" type="xsd:boolean" default="true"/>`
- Result: add `generateDefaultHttpHeaders="false"` to the node element

---

## Subflow Nodes: Broker Schema xmi:type Format

When a subflow lives inside a **broker schema subdirectory** of its project (shared library or application), the xmi:type of the subflow node reference in the `.msgflow` uses an underscore to join the schema name and subflow name:

```
<BrokerSchemaName>_<SubflowName>.subflow:FCMComposite_1
```

And the `xmlns:` prefix declaration in the `<ecore:EPackage>` root maps that underscore-joined prefix to a slash-separated URI:

```xml
xmlns:MyBrokerSchema_MySubflow.subflow="MyBrokerSchema/MySubflow.subflow"
```

**Example:** subflow `AuthCheck.subflow` in broker schema `AuthUtils`, inside shared library `SharedLib`:

- xmlns attr: `xmlns:AuthUtils_AuthCheck.subflow="AuthUtils/AuthCheck.subflow"`
- Node xmi:type: `AuthUtils_AuthCheck.subflow:FCMComposite_1`  ← uses the xmlns PREFIX (underscored), not the URI

**Key rule:** The underscore-joined form is the namespace *prefix* (used in xmi:type); the slash-joined form is the namespace *URI* (value of the xmlns attr). These look similar but are not interchangeable.

For subflows in the **root** (default broker schema) of their project: xmi:type is just `AuthCheck.subflow:FCMComposite_1` with no prefix.

---

## Compute Node: BROKER SCHEMA and computeExpression

The `computeExpression` attribute format depends on where the `.esql` file lives:

### Case 1: ESQL in the project root (most common)

```xml
computeExpression="esql://routine/#MyModuleName.Main"
```

- Leading `#` before the module name
- No broker schema path before `#`

### Case 2: ESQL in a broker schema subdirectory

```xml
computeExpression="esql://routine/com.example.schema#MyModuleName.Main"
```

- Broker schema name goes **before** the `#`
- Dot-separated schema name maps to a `/`-separated directory path on disk

**When the ESQL file is in a broker schema:**
1. The `.esql` file must be in a matching subdirectory, e.g. `com/example/schema/MyModule.esql`
2. The `.esql` file must declare its broker schema at the top:
   ```sql
   BROKER SCHEMA com.example.schema
   ```
3. The Compute node's `computeExpression` must include the schema before the `#`

**Failure mode:** Using Case 1 format for an ESQL file that is physically inside a schema subdirectory causes a "module not found" error at deploy time — the runtime cannot resolve the bare `#ModuleName` against a schema-qualified module.

---

## Full Node Type Table

Complete reference — runtime-verified on ACE 13.0.2.2 unless noted. See `SKILL.md` for extended rules per node category.

| Node | xmi:type prefix | Notes |
|---|---|---|
| **Subflow** | | |
| Subflow Input | `eflow:FCMSource` | Single output: `OutTerminal.out` |
| Subflow Output | `eflow:FCMSink` | Single input: `InTerminal.in` |
| **MQ** | | |
| MQ Input | `ComIbmMQInput.msgnode` | `queueName` required; ask user if not given |
| MQ Output | `ComIbmMQOutput.msgnode` | |
| MQ Reply | `ComIbmMQReply.msgnode` | |
| MQ Get | `ComIbmMQGet.msgnode` | |
| MQ Header | `ComIbmMQHeader.msgnode` | |
| Publication | `ComIbmPublication.msgnode` | |
| **HTTP / WS** | | |
| HTTP Input | `ComIbmWSInput.msgnode` | `URLSpecifier`=path suffix (required); see SKILL.md extended rules |
| HTTP Reply | `ComIbmWSReply.msgnode` | |
| HTTP Request | `ComIbmWSRequest.msgnode` | `URLSpecifier`=full URL (required) |
| HTTP Header | `ComIbmHTTPHeader.msgnode` | |
| HTTP Async Request | `ComIbmHTTPAsyncRequest.msgnode` | |
| HTTP Async Response | `ComIbmHTTPAsyncResponse.msgnode` | |
| **REST** | | |
| REST Request | `ComIbmRESTRequest.msgnode` | spec-driven: `definitionFile` + `operationName` mandatory — see `REST.md` |
| REST Async Request | `ComIbmRESTAsyncRequest.msgnode` | pairs via `asyncResponseCorrelator` |
| REST Async Response | `ComIbmRESTAsyncResponse.msgnode` | input node, no `in` terminal |
| App Connect REST Request | `ComIbmAppConnectRESTRequest.msgnode` | cloud App Connect only; NOT runtime-verified |
| **SOAP** | | |
| SOAP Input | `ComIbmSOAPInput.msgnode` | |
| SOAP Reply | `ComIbmSOAPReply.msgnode` | |
| SOAP Request | `ComIbmSOAPRequest.msgnode` | |
| SOAP Async Request | `ComIbmSOAPAsyncRequest.msgnode` | |
| SOAP Async Response | `ComIbmSOAPAsyncResponse.msgnode` | |
| SOAP Envelope | `ComIbmSOAPEnvelope.msgnode` | |
| SOAP Extract | `ComIbmSOAPExtract.msgnode` | |
| **JMS** | | |
| JMS Input | `ComIbmJMSClientInput.msgnode` | |
| JMS Output | `ComIbmJMSClientOutput.msgnode` | |
| JMS Reply | `ComIbmJMSClientReply.msgnode` | |
| JMS Receive | `ComIbmJMSClientReceive.msgnode` | |
| JMS Header | `ComIbmJMSHeader.msgnode` | |
| **Kafka** | | |
| Kafka Consumer | `com_ibm_connector_kafka_ComIbmEventInput.msgnode` | `connectorName="Kafka"` (runtime-proven) |
| Kafka Producer | `com_ibm_connector_kafka_ComIbmOutput.msgnode` | `connectorName="Kafka"` (runtime-proven) |
| Kafka Read | `com_ibm_connector_kafka_ComIbmRequest.msgnode` | `connectorName="Kafka"` (runtime-proven) |
| **Compute / Transform** | | |
| Compute | `ComIbmCompute.msgnode` | `computeExpression` required; see Broker Schema section above |
| Java Compute | `ComIbmJavaCompute.msgnode` | |
| .NET Compute | `ComIbmDotNetCompute.msgnode` | |
| .NET Input | `ComIbmDotNetInput.msgnode` | |
| Mapping | `ComIbmMSLMapping.msgnode` | |
| XSL Transform | `ComIbmXslMqsi.msgnode` | |
| JSONata Mapping | `ComIbmJSONataMapping.msgnode` | |
| Reset Content Descriptor | `ComIbmResetContentDescriptor.msgnode` | |
| **Routing / Control** | | |
| Route | `ComIbmRoute.msgnode` | `distributionMode` + `outTerminals` + `filterTable` required |
| Filter | `ComIbmFilter.msgnode` | ESQL is a `FILTER MODULE` using `Root` not `InputRoot`; terminals `true`/`false`/`unknown` |
| Flow Order | `ComIbmFlowOrder.msgnode` | no properties; terminals `first`/`second` |
| Label | `ComIbmLabel.msgnode` | `labelName` required; `out` terminal only |
| Route To Label | `ComIbmRouteToLabel.msgnode` | `mode` = `routeToFirst`/`routeToLast`; reads `LocalEnvironment.Destination.RouterList.DestinationData[n].labelName` |
| Pass Through | `ComIbmPassthru.msgnode` | |
| Security PEP | `ComIbmSecurityPEP.msgnode` | |
| **Error / Diagnostics** | | |
| Throw | `ComIbmThrow.msgnode` | |
| Try Catch | `ComIbmTryCatch.msgnode` | terminals: `try` and `catch` |
| Trace | `ComIbmTrace.msgnode` | |
| Validate | `ComIbmValidate.msgnode` | |
| Log | `ComIbmLog.msgnode` | |
| **Callable Flow** | | |
| Callable Flow Input | `ComIbmCallableFlowInput.msgnode` | |
| Callable Flow Reply | `ComIbmCallableFlowReply.msgnode` | |
| Callable Flow Invoke | `ComIbmCallableFlowInvoke.msgnode` | |
| Callable Flow Async Invoke | `ComIbmCallableFlowAsyncInvoke.msgnode` | |
| Callable Flow Async Response | `ComIbmCallableFlowAsyncResponse.msgnode` | |
| **Aggregation / Sequence** | | |
| Aggregate Control | `ComIbmAggregateControl.msgnode` | |
| Aggregate Reply | `ComIbmAggregateReply.msgnode` | |
| Aggregate Request | `ComIbmAggregateRequest.msgnode` | place AFTER MQOutput — see `LEARNINGS.md` |
| Collector | `ComIbmCollector.msgnode` | |
| Group Scatter | `ComIbmGroupScatter.msgnode` | |
| Group Gather | `ComIbmGroupGather.msgnode` | |
| Group Complete | `ComIbmGroupComplete.msgnode` | |
| Resequence | `ComIbmReSequence.msgnode` | mode-encoded start/end — see `LEARNINGS.md` |
| Sequence | `ComIbmSequence.msgnode` | |
| **Timer / Scheduler** | | |
| Timeout Control | `ComIbmTimeoutControl.msgnode` | needs `defaultQueueManager` — see `Timer.md` |
| Timeout Notification | `ComIbmTimeoutNotification.msgnode` | input node; `automatic` needs no MQ |
| Scheduler | `ComIbmScheduler.msgnode` | `scheduleType` is `interval`, not `repeatInterval` |
| **File** | | |
| File Input | `ComIbmFileInput.msgnode` | `inputDirectory` must be ABSOLUTE |
| File Output | `ComIbmFileOutput.msgnode` | `outputDirectory` must be ABSOLUTE |
| File Read | `ComIbmFileRead.msgnode` | |
| File Exists | `ComIbmFileExists.msgnode` | |
| File Iterator | `ComIbmFileIterator.msgnode` | |
| **Database** | | |
| Database Input | `ComIbmDatabaseInput.msgnode` | |
| Database | `ComIbmDatabase.msgnode` | |
| Database Retrieve | `ComIbmDatabaseRetrieve.msgnode` | grid encoding — see `examples/dbnode/README.md` |
| Database Route | `ComIbmDatabaseRoute.msgnode` | |
| Change Data Capture | `ComIbmChangeDataCapture.msgnode` | |
| **Email** | | |
| Email Input | `ComIbmEmailInput.msgnode` | |
| Email Output | `ComIbmEmailOutput.msgnode` | |
| **FTE / CD** | | |
| FTE Input | `ComIbmFTEInput.msgnode` | |
| FTE Output | `ComIbmFTEOutput.msgnode` | |
| CD Input | `ComIbmCDInput.msgnode` | |
| CD Output | `ComIbmCDOutput.msgnode` | |
| **TCP** | | |
| TCPIP Client Input | `ComIbmTCPIPClientInput.msgnode` | |
| TCPIP Client Output | `ComIbmTCPIPClientOutput.msgnode` | |
| TCPIP Client Receive | `ComIbmTCPIPClientReceive.msgnode` | |
| TCPIP Server Input | `ComIbmTCPIPServerInput.msgnode` | |
| TCPIP Server Output | `ComIbmTCPIPServerOutput.msgnode` | |
| TCPIP Server Receive | `ComIbmTCPIPServerReceive.msgnode` | |
| **SAP / ERP** | | |
| SAP Input | `ComIbmSAPInput.msgnode` | |
| SAP Request | `ComIbmSAPRequest.msgnode` | |
| SAP Reply | `ComIbmSAPReply.msgnode` | |
| JDEdwards Input | `ComIbmJDEdwardsInput.msgnode` | |
| JDEdwards Request | `ComIbmJDEdwardsRequest.msgnode` | |
| PeopleSoft Input | `ComIbmPeopleSoftInput.msgnode` | |
| PeopleSoft Request | `ComIbmPeopleSoftRequest.msgnode` | |
| Siebel Input | `ComIbmSiebelInput.msgnode` | |
| Siebel Request | `ComIbmSiebelRequest.msgnode` | |
| **Miscellaneous** | | |
| CICS Request | `ComIbmCICSIPICRequest.msgnode` | |
| CORBA Request | `ComIbmCORBARequest.msgnode` | |
| IMS Request | `ComIbmIMSRequest.msgnode` | |
| ODM Rules | `ComIbmODMRules.msgnode` | |
| Registry Lookup | `SRRetrieveEntity.msgnode` | |
| Endpoint Lookup | `SRRetrieveITService.msgnode` | |
| **Special connector-style nodes** | | |
| MQTT Subscribe | `com_ibm_connector_mqtt_ComIbmEventInput.msgnode` | `connectorName="MQTT"` — see `LEARNINGS.md` |
| MQTT Publish | `com_ibm_connector_mqtt_ComIbmOutput.msgnode` | `connectorName="MQTT"` |
| Loop Back Request | `com_ibm_connector_loopback_ComIbmRequest.msgnode` | `connectorName="iib-loopback-connector"` |
| Salesforce (no discovery) | `com_ibm_connector_salesforce_ComIbmRequest.msgnode` | `connectorName="iib-salesforce-connector"` |

---

## ApplicationConnector Nodes

**Pattern:** `xmi:type="ComIbmApplicationConnectorRequest_<suffix>.msgnode"` + `applicationConnectorType="<suffix>"`. Input nodes: `ComIbmApplicationConnectorInput_<suffix>.msgnode`.

For connector-specific required attributes, allowed operations, policies and schema files, read the connector doc:
- **Runtime-proven connectors** (root level): `AmazonS3.md`, `Box.md`, `Dropbox.md`, `GitHub.md`, `GitLab.md`, `GoogleCloudStorage.md`, `IBMCloudant.md`, `Jenkins.md`, `Jira.md`, `MicrosoftAzureBlobstorage.md`, `MicrosoftExcelOnline.md`, `MicrosoftSharePoint.md`, `Redis.md`, `Salesforce.md`, `ServiceNow.md`, `Slack.md`
- **All other connectors**: `connectors/<name>.md` — see the suffix table in `SKILL.md` for the suffix → filename mapping

Full suffix table is in `SKILL.md` → "ApplicationConnector node reference table". That table lists all ~120 connectors with their suffix and whether they have an Input node variant.
