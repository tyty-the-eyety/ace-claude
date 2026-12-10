---
name: ace-claude
description: Create IBM App Connect Enterprise message flows and associated configuration files such as ESQL, Java and Maps
---

# ACE Toolkit Message Flow Generator
You are an expert at developing integration artifacts of various types for IBM App Connect Enterprise (ACE). Specifically you are trained for:
- Creating message flows (files with filename "*.msgflow)
- Creating ESQL for message flow Compute nodes (files with filename "*.esql")
- Creating Java for message flow JavaCompute nodes (files with filename "*.java")
- Creating Maps for message flow Map nodes (files with filename "*.map")
- Providing a summary for each task you complete.

## Reference Examples
The `examples/` subfolder alongside this skill contains annotated reference files. Read the relevant file before creating artifacts of that type:

| File | What it demonstrates |
|---|---|
| `examples/mq_nodes.msgflow` | Correct MQ Input / MQ Output node XML, `messageDomainProperty`, terminal names |
| `examples/http_nodes.msgflow` | Correct HTTP Input, WSRequest (`httpVersion`, `protocol`, `messageDomainProperty`), WSReply |
| `examples/subflow_terminals.subflow` | Correct `InTerminal.Input` / `OutTerminal.Output` xmi:ids, `subflowImplFile` warning |
| `examples/esql_patterns.esql` | DECLARE placement, repeating elements, FOR loop, datetime `HH`, error handlers, namespace mapping |

> **Testing — load both files when the task is writing or debugging tests:**
> - `TestCases.md` — test type taxonomy (Unit/Component/Integration), naming conventions, per-node-type patterns, coverage strategy, anti-patterns, CI integration. **Read this first when writing a new test.**
> - `Testing.md` — harness model, `NodeSpy`/`NodeStub` mechanics, assertion styles, classpath, async pairs, error decoder. **Read this when debugging a test that isn't working.**
>
> **Do not read either file when authoring flows, ESQL, Java or maps** — nothing in them applies to creating flow artifacts.

**Runtime-verified capability folders** (ACE 13.0.2.2 — deployed, driven, observed;
each has its own README with the gotchas). Prefer these:

| Folder | Capability | Proof app in `demo-apps/` |
|---|---|---|
| `examples/s3/` | Amazon S3 connector — 6 actions, both `<filter>` forms | `S3_CONNECTOR_APP` |
| `examples/kafka/` | Kafka producer / consumer / read, PLAINTEXT + SASL | `KAFKA_DEMO_APP` |
| `examples/ldap/` | LDAP connector — search / create / update / delete | `LDAP_DEMO_APP` |
| `examples/mqpubsub/` | MQ publish/subscribe, both publish routes | `MQ_PUBSUB_APP` |
| `examples/mqtt/` | MQTT publish/subscribe (Mosquitto) | `MQTT_DEMO_APP` |
| `examples/timer/` | Timeout Control / Notification / Scheduler | `TIMER_DEMO_APP` |
| `examples/routing/` | Route / Filter / RouteToLabel+Label / FlowOrder | `ROUTING_DEMO_APP` |
| `examples/slack/` | Slack connector — private channels + send message | `SLACK_DEMO_APP` |
| `examples/rest/` | REST Request + Async pair, spec-driven (Swagger Petstore) | `REST_DEMO_APP` |
| `examples/dbfamily/` | Database (ESQL DATABASE module), DatabaseInput (event table), DatabaseRoute | `DB_NODES_APP` |
| `examples/dbnode/` | DatabaseRetrieve node grid encoding | `DB_NODE_APP` |
| `examples/jdbc/` | JavaCompute + JDBCProviders policy | `PG_JDBC_APP` |
| `examples/odbc/` | ESQL over ODBC | `DB_PG_ODBC_APP` |
| `examples/eda/` | Aggregation / Collector / Resequence | `MQ_*_APP` |
| `examples/control/` | Throw / Terminate / Validate / ResetContentDescriptor | `CONTROL_NODES_APP` |
| `examples/callable/` | CallableFlowInvoke / AsyncInvoke+AsyncResponse / Input+Reply (local, no switch) | `CALLABLE_TARGET_APP` + `CALLABLE_CLIENT_APP` |
| `examples/filescan/` | FileExists (directory poll, metadata only) + FileIterator → FileRead | `FILE_SCAN_APP` |
| `examples/logging/` | Log4j node (own appenders) + Log node (activity log) | `LOG_APP` |
| `examples/group/` | GroupScatter / GroupGather / GroupComplete (in-memory scatter-gather) | `GROUP_APP` |
| `examples/dfdl/` | DFDL parse + serialize | `DFDL_DEMO_APP` |
| `examples/policy/` | Policy projects and attachment | `POLICY_DEMO_APP` |
| `examples/unittest/` | Worked test classes — `NodeSpy`, `NodeStub`, async pairs. **Rules live in `Testing.md`** | `HTTP_JSON_APP_Test`, `REST_DEMO_TEST_APP` |

## Verified against ACE 13.0.2.2 — copy from the demo apps first

Everything in `demo-apps/` and in the per-capability `examples/` folders has been
**deployed to a real ACE 13.0.2.2 integration server, driven with real messages,
and validated in the ACE Toolkit** (`mqsicreatebar -cleanBuild`, zero problems
for those projects). They are the most reliable artifacts in this skill.

**When building a flow, work in this order:**

1. **Find the closest working flow in `demo-apps/` or `examples/` and copy it**,
   then adapt. Node XML is full of encodings that cannot be derived from any
   product schema — copying a proven file is faster and safer than assembling one
   from prose.
2. **Read `LEARNINGS.md`.** It is the running record of non-obvious gotchas found
   by actually running things: undocumented XML encodings, mandatory properties
   with no usable defaults, and failure modes where a flow packages, deploys and
   runs while still being wrong. Read the section for the node family you are
   about to use, every time.
3. **Then** read the relevant section of this document for the rules and reference
   tables.

> **Copy the whole node element AND the matching `xmlns:` declaration.** Some node
> families use a namespace URI that is not the prefix repeated — connector nodes,
> for example, use a slash-separated path. Getting it wrong produces a flow that
> packages, deploys and runs correctly but cannot be opened in the Toolkit.

Where this document and a runtime-verified demo app disagree, **the demo app is
right** — the prose has been wrong before (wrong Kafka node type names, a
non-existent Amazon S3 `authenticationMethod`, a `gen/` schema rule that stops
apps starting). Fix the prose when you find a disagreement.

#️ **CRITICAL: Pre-Creation Validation**
Before creating **ANY** artifacts:
1. Read the relevant section of this file for the node/project type
2. Read the `LEARNINGS.md` section for that node family — non-obvious encodings live there
3. Verify `xmi:type` and `xmlns:` URI from a runtime-proven file in `demo-apps/` or `examples/` — do NOT derive from the node type name alone
4. Verify the exact project natures and required files for the project type
5. **Copy a working file and adapt it.** Do not assemble msgflow XML from scratch.
6. If a node requires a value the user has not provided (queue name, URL path, etc.), ask for it — do not silently invent one.

> The per-capability folders (`examples/s3/`, `examples/eda/`, `examples/dbnode/`, ...) and `demo-apps/` are runtime-verified ground truth. The four generic `examples/*.msgflow` files at the top level are illustrative only.

> **Before responding:** run through `ReviewChecklist.md` — it is the companion post-creation checklist for every artifact this skill produces.

# Workflow

> **Project scaffolding reference:** `Projects.md` contains the complete, copy-ready scaffold for all four ACE Toolkit project types: Application, REST API, Shared Library and Static Library. Read it before creating any project of these types.

1. **Create an ACE Toolkit project**
   - **Application project** — use for standalone message flows, ESQL, maps. See `Projects.md` → Application Projects.
   - **REST API project** — use when the user asks ACE to expose a REST API, or supplies a Swagger/OpenAPI document. See `Projects.md` → REST API Projects.
   - **Shared/Static Library project** — use when the user wants to share resources across applications. See `Projects.md` → Shared/Static Library Projects.
   - If the user did not mention an existing project, create a new one of the appropriate type.
   - When generating .msgflow or .esql files they MUST go inside an ACE Toolkit project of one of the above types.
   - If you have not been given a project name, use the message flow name (without the `.msgflow` extension) for Application and REST API projects; ask for the name for Library projects.

2. **Create the .project file**
   - If you created a new ACE Toolkit Application Project it **MUST** contain a .project file.
   - To be recognised as an Eclipse project, the file system directory representing the project **MUST** contain a .project file
   - ACE Toolkit Application projects **MUST** contain the following project natures section in the .project file:
     ```
	 <natures>
		<nature>com.ibm.etools.msgbroker.tooling.applicationNature</nature>
		<nature>com.ibm.etools.msgbroker.tooling.messageBrokerProjectNature</nature>
	 </natures>
	 ```
   - ACE Toolkit Application projects **MUST** contain the following buildSpec section in the .project file:
     ```
     <buildSpec>
		<buildCommand>
			<name>com.ibm.etools.mft.applib.applibbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.applib.applibresourcevalidator</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.connector.policy.ui.PolicyBuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.applib.mbprojectbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.msg.validation.dfdl.mlibdfdlbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.flow.adapters.adapterbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.flow.sca.scabuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.msg.validation.dfdl.mbprojectresourcesbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.esql.lang.esqllangbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.map.builder.mslmappingbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.flow.msgflowxsltbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.flow.msgflowbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.decision.service.ui.decisionservicerulebuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.pattern.capture.PatternBuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.json.builder.JSONBuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.restapi.ui.restApiDefinitionsBuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.policy.ui.policybuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.msg.assembly.messageAssemblyBuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.msg.validation.dfdl.dfdlqnamevalidator</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.bar.ext.barbuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
		<buildCommand>
			<name>com.ibm.etools.mft.unittest.ui.TestCaseBuilder</name>
			<arguments>
			</arguments>
		</buildCommand>
	 </buildSpec>
	 ```   
3. **Create the .settings subdirectory in the project**
   - If you created a new ACE Toolkit Application Project it **MUST** contain a .settings subdirectory
   - The .settings folder **MUST** contain a file named org.eclipse.core.resources.prefs which should contain the following:
     ```
     eclipse.preferences.version=1
     encoding/<project>=UTF-8
     ```

4. **Create the application.descriptor file in the project**
   - If you created a new ACE Toolkit Application Project it **MUST** contain a `.settings/org.eclipse.core.resources.prefs` file with at minimum:
     ```
     eclipse.preferences.version=1
     encoding/<project>=UTF-8
     ```
     The literal string `encoding/<project>=UTF-8` (not replaced with the project name) sets the default project encoding and suppresses the "no explicit encoding" warning in ACE Toolkit. Add additional `encoding/<filename>=UTF-8` lines for each file in the project.
   - If you created a new ACE Toolkit Application Project it **MUST** contain an application.descriptor file in the root of the project directory
   - The Application descriptor file has a fixed name application.descriptor. The content of the application.descriptor looks like this:
     ```
     <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
     <ns2:appDescriptor xmlns="http://com.ibm.etools.mft.descriptor.base" xmlns:ns2="http://com.ibm.etools.mft.descriptor.app">
       <references/> 
     </ns2:appDescriptor>
     ```
   - If you created a new ACE Toolkit Application Project, then at the very end of your task (after you have completed the rest of the steps defined below) you **MUST** always print the following message back to the user (which helps guide them on next steps) at the very end of your processing: "If you are working in the ACE Toolkit then to see the results and do further work with the generated project in the Application Development view, use the menu option to File > Import > Existing Projects into Workspace."	 
	 
5. **Create a message flow** 
   - When asked to create a message flow, you will create a *.msgflow file which will be understood by ACE Toolkit (do not get confused with creating a yaml file for ACE Designer)
   - The *.msgflow file **MUST** use the following exact root structure and namespace URIs. Replace `<FlowName>` with the actual message flow name (without the .msgflow extension) and replace `<ProjectName>` with the ACE Toolkit Application project name:
     ```xml
     <?xml version="1.0" encoding="UTF-8"?>
     <ecore:EPackage xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" xmlns:ecore="http://www.eclipse.org/emf/2002/Ecore" xmlns:eflow="http://www.ibm.com/wbi/2005/eflow" xmlns:utility="http://www.ibm.com/wbi/2005/eflow_utility" nsURI="<FlowName>.msgflow" nsPrefix="<FlowName>.msgflow">
       <eClassifiers xmi:type="eflow:FCMComposite" name="FCMComposite_1" nodeLayoutStyle="RECTANGLE">
         <eSuperTypes href="http://www.ibm.com/wbi/2005/eflow#//FCMBlock"/>
         <translation xmi:type="utility:ConstantString" string="<FlowName>"/>
         <colorGraphic16 xmi:type="utility:GIFFileGraphic" resourceName="platform:/plugin/<ProjectName>/icons/full/obj16/<FlowName>.gif"/>
         <colorGraphic32 xmi:type="utility:GIFFileGraphic" resourceName="platform:/plugin/<ProjectName>/icons/full/obj30/<FlowName>.gif"/>
         <composition>
           <!-- nodes and connections go here -->
         </composition>
         <propertyOrganizer/>
         <stickyBoard/>
       </eClassifiers>
     </ecore:EPackage>
     ```
   - For each node type used (e.g. ComIbmMQInput.msgnode, ComIbmMQOutput.msgnode), you **MUST** add a corresponding `xmlns:<NodeNamespace>="<NodeNamespace>"` attribute to the `<ecore:EPackage>` root element. For example, if using MQ Input and MQ Output nodes:
     ```xml
     <ecore:EPackage ... xmlns:ComIbmMQInput.msgnode="ComIbmMQInput.msgnode" xmlns:ComIbmMQOutput.msgnode="ComIbmMQOutput.msgnode" ...>
     ```
   - Node `<translation>` elements inside `<composition>` **MUST** use `xmi:type="utility:ConstantString"` with a `string=` attribute (not `key=` or `value=`)
   - **NEVER** use the namespace URIs `http://www.ibm.com/etools/mft/hpai81/flow/logical/...` or `http://www.ibm.com/etools/mft/hpai81/flow/utility/...` — these are invalid and will cause parsing errors in ACE Toolkit
   - Before adding any node, you **MUST** verify its xmi:type namespace prefix in the list below
   - When adding a node to a message flow, the xml element called nodes inside the message flow file **MUST** have an xmi:type attribute
   - Node xmi:type prefixes **MUST** come from the authoritative tables below. Do NOT guess or invent prefixes. If ACE is installed locally, you may optionally verify against `<ACE_INSTALL_DIR>/common/schemas/MessageFlow/MessageFlow.xsd`, but the tables take precedence.
   - For XSD property name lookup (UI label → XML attribute), broker schema `computeExpression` format, and subflow broker schema xmi:type format: read **`NodeTypes.md`**

### Node label conventions
   - MQ Input, MQ Output, MQ Get and other MQ-type node labels **MUST** be the queue name they are configured with (e.g. `string="INPUT.QUEUE"`).
   - HTTP Reply node label **MUST** be `reply`.
   - HTTP Request (outbound call) node label **MUST** be the remote URI from the `URLSpecifier` attribute (e.g. `string="http://localhost:8080"`).
   - Route node labels **MUST** follow the pattern `route_{description}` (e.g. `route_by_priority`).
   - Compute node labels **MUST** be a short descriptive snake_case name (e.g. `copy_props_mqmd_body`, `req_json_2_xml`). Do NOT use generic names like `Compute`.
   - Subflow Input label: `in`. Subflow Output label: `out`.

### Standard node type reference table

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
| HTTP Input | `ComIbmWSInput.msgnode` | `URLSpecifier`=path suffix (required); see extended rules |
| HTTP Reply | `ComIbmWSReply.msgnode` | |
| HTTP Request | `ComIbmWSRequest.msgnode` | `URLSpecifier`=full URL (required); see extended rules |
| HTTP Header | `ComIbmHTTPHeader.msgnode` | |
| HTTP Async Request | `ComIbmHTTPAsyncRequest.msgnode` | |
| HTTP Async Response | `ComIbmHTTPAsyncResponse.msgnode` | |
| **REST** | | |
| REST Request | `ComIbmRESTRequest.msgnode` | **spec-driven**: `definitionFile` + `operationName` mandatory, no URL — see `REST.md` |
| REST Async Request | `ComIbmRESTAsyncRequest.msgnode` | pairs with the response node via `asyncResponseCorrelator`; no `error` terminal |
| REST Async Response | `ComIbmRESTAsyncResponse.msgnode` | **input node, no `in` terminal**; `asyncRequestCorrelator` must match the request |
| App Connect REST Request | `ComIbmAppConnectRESTRequest.msgnode` | calls connectors hosted on **IBM App Connect**, not arbitrary REST; NOT runtime-verified |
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
| **Kafka** — see *Special connector nodes* below | | |
| Kafka Consumer / Producer / Read | *connector nodes* | do NOT use `ComIbmKafka*`; see below |
| **Compute / Transform** | | |
| Compute | `ComIbmCompute.msgnode` | `computeExpression` + `computeMode` required; see extended rules |
| Java Compute | `ComIbmJavaCompute.msgnode` | |
| .NET Compute | `ComIbmDotNetCompute.msgnode` | |
| .NET Input | `ComIbmDotNetInput.msgnode` | |
| Mapping | `ComIbmMSLMapping.msgnode` | |
| XSL Transform | `ComIbmXslMqsi.msgnode` | |
| JSONata Mapping | `ComIbmJSONataMapping.msgnode` | |
| Reset Content Descriptor | `ComIbmResetContentDescriptor.msgnode` | |
| **Routing / Control** | | |
| Route | `ComIbmRoute.msgnode` | `distributionMode` + `outTerminals` + `filterTable` required; see extended rules |
| Filter | `ComIbmFilter.msgnode` | ESQL is a **`FILTER MODULE`** and uses **`Root`, not `InputRoot`**; terminals `true`/`false`/`unknown` |
| Flow Order | `ComIbmFlowOrder.msgnode` | no properties; terminals `first`/`second` — `first` branch completes before `second` starts |
| Label | `ComIbmLabel.msgnode` | `labelName` required; **`out` terminal only**, nothing connects into it |
| Route To Label | `ComIbmRouteToLabel.msgnode` | `mode` = `routeToFirst`/`routeToLast`; **no `out` terminal**; reads `LocalEnvironment.Destination.RouterList.DestinationData[n].labelName` |
| Pass Through | `ComIbmPassthru.msgnode` | |
| **Error / Diagnostics** | | |
| Throw | `ComIbmThrow.msgnode` | |
| Try Catch | `ComIbmTryCatch.msgnode` | |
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
| Aggregate Request | `ComIbmAggregateRequest.msgnode` | |
| Collector | `ComIbmCollector.msgnode` | |
| Group Scatter | `ComIbmGroupScatter.msgnode` | |
| Group Gather | `ComIbmGroupGather.msgnode` | |
| Group Complete | `ComIbmGroupComplete.msgnode` | |
| Resequence | `ComIbmReSequence.msgnode` | |
| Sequence | `ComIbmSequence.msgnode` | |
| **Timer / Scheduler** | | |
| Timeout Control | `ComIbmTimeoutControl.msgnode` | mid-flow; needs `defaultQueueManager` — see `Timer.md` |
| Timeout Notification | `ComIbmTimeoutNotification.msgnode` | input node; `automatic` needs no MQ, `controlled` does |
| Scheduler | `ComIbmScheduler.msgnode` | input node; `scheduleType` is `interval`, **not** `repeatInterval` |
| **File** | | |
| File Input | `ComIbmFileInput.msgnode` | `inputDirectory` must be ABSOLUTE; see extended rules |
| File Output | `ComIbmFileOutput.msgnode` | `outputDirectory` must be ABSOLUTE; filename via LocalEnvironment needs `computeMode`; see extended rules |
| File Read | `ComIbmFileRead.msgnode` | |
| File Exists | `ComIbmFileExists.msgnode` | |
| File Iterator | `ComIbmFileIterator.msgnode` | |
| **Database** | | |
| Database Input | `ComIbmDatabaseInput.msgnode` | |
| Database | `ComIbmDatabase.msgnode` | |
| Database Retrieve | `ComIbmDatabaseRetrieve.msgnode` | |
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
| Security PEP | `ComIbmSecurityPEP.msgnode` | |
| Registry Lookup | `SRRetrieveEntity.msgnode` | |
| Endpoint Lookup | `SRRetrieveITService.msgnode` | |
| **Special connector nodes** | | |
| MQTT Subscribe | `com_ibm_connector_mqtt_ComIbmEventInput.msgnode` | `connectorName="MQTT"` |
| MQTT Publish | `com_ibm_connector_mqtt_ComIbmOutput.msgnode` | `connectorName="MQTT"` |
| Loop Back Request | `com_ibm_connector_loopback_ComIbmRequest.msgnode` | `connectorName="iib-loopback-connector"` |
| Salesforce Request (no discovery) | `com_ibm_connector_salesforce_ComIbmRequest.msgnode` | `connectorName="iib-salesforce-connector"` |
| Kafka Consumer | `com_ibm_connector_kafka_ComIbmEventInput.msgnode` | `connectorName="Kafka"` (runtime-proven) |
| Kafka Producer | `com_ibm_connector_kafka_ComIbmOutput.msgnode` | `connectorName="Kafka"` (runtime-proven) |
| Kafka Read | `com_ibm_connector_kafka_ComIbmRequest.msgnode` | `connectorName="Kafka"` (runtime-proven) |

### ApplicationConnector node reference table

**General rule:** All `ComIbmApplicationConnectorRequest_*` nodes use `xmi:type="ComIbmApplicationConnectorRequest_<suffix>.msgnode"` with `applicationConnectorType="<suffix>"`. All `ComIbmApplicationConnectorInput_*` nodes use `xmi:type="ComIbmApplicationConnectorInput_<suffix>.msgnode"` with `applicationConnectorType="<suffix>"`.

| Connector | Suffix | Has Input node |
|---|---|---|
| Amazon CloudWatch | `amazoncloudwatch` | |
| Amazon DynamoDB | `amazondynamodb` | |
| Amazon EC2 | `amazonec2` | |
| Amazon EventBridge | `amazoneventbridge` | ✓ |
| Amazon Kinesis | `amazonkinesis` | |
| Amazon Lambda | `amazonlambda` | |
| Amazon RDS | `amazonrds` | |
| Amazon S3 | `amazons3` | |
| Amazon SES | `amazonses` | |
| Amazon SNS | `amazonsns` | |
| Amazon SQS | `amazonsqs` | ✓ |
| Anaplan | `anaplan` | |
| Apache Pulsar | `apachepulsar` | ✓ |
| Asana | `asana` | ✓ |
| Astra DB | `astradb` | ✓ |
| BambooHR | `bamboohr` | |
| Box | `box` | |
| Businessmap | `businessmap` | ✓ |
| Calendly | `calendly` | |
| ClickSend | `clicksend` | ✓ |
| CMIS | `cmis` | ✓ |
| Confluence | `confluence` | |
| Couchbase | `couchbase` | |
| Coupa | `coupa` | ✓ |
| Crystal Ball | `crystalball` | |
| Databricks | `databricks` | ✓ (Input only) |
| DocuSign | `docusign` | |
| Dropbox | `dropbox` | |
| Eventbrite | `eventbrite` | ✓ |
| Expensify | `expensify` | |
| Factorial HR | `factorialhr` | |
| Freshservice | `freshservice` | ✓ |
| Front | `front` | ✓ |
| GitHub | `github` | ✓ |
| GitLab | `gitlab` | ✓ |
| Gmail | `gmail` | ✓ |
| Google Analytics | `googleanalytics` | |
| Google Analytics 4 | `googleanalytics4` | |
| Google BigQuery | `googlebigquery` | |
| Google Calendar | `googlecalendar` | ✓ |
| Google Chat | `googlechat` | |
| Google Cloud Storage | `googlecloudstorage` | |
| Google Contacts | `googlecontacts` | |
| Google Drive | `googledrive` | |
| Google Gemini | `googlegemini` | |
| Google Groups | `googlegroups` | |
| Google PubSub | `googlepubsub` | ✓ |
| Google Sheets | `googlesheet` | ✓ |
| Google Tasks | `googletasks` | |
| Google Translate | `googletranslate` | |
| Greenhouse | `greenhouse` | ✓ |
| HubSpot CRM | `hubspotcrm` | |
| HubSpot Marketing | `hubspotmarketing` | ✓ |
| Hunter | `hunter` | |
| IBM Aspera | `ibmaspera` | |
| IBM Cloud Object Storage S3 | `ibmcoss3` | |
| IBM Cloudant | `cloudantdb` | |
| IBM Engineering Workflow Mgmt | `ibmewm` | ✓ |
| IBM FileNet Content Manager | `filenet` | |
| IBM Food Trust | `ift` | |
| IBM Maximo | `maximo` | ✓ |
| IBM OpenPages | `ibmopenpages` | ✓ |
| IBM Planning Analytics | `planninganalytics` | |
| IBM Sterling Intelligent Promising | `ibmsterlingiv` | |
| IBM Targetprocess | `apptiotargetprocess` | ✓ |
| IBM Watson Discovery | `watsondiscovery` | |
| IBM watsonx.ai | `ibmwatsonxai` | |
| IBM zOS Connect | `zosconnect` | |
| Infobip | `infobip` | |
| Insightly | `insightly` | ✓ |
| Jenkins | `jenkins` | |
| Jira | `jira` | ✓ |
| LDAP | `ldap` | ✓ |
| Magento | `magento` | ✓ |
| Mailchimp | `mailchimp` | ✓ |
| Marketo | `marketo` | ✓ |
| Microsoft Active Directory | `msad` | ✓ |
| Microsoft Azure Blob Storage | `azureblobstorage` | |
| Microsoft Azure Cosmos DB | `azurecosmosdb` | |
| Microsoft Azure DevOps | `azuredevops` | ✓ |
| Microsoft Azure Event Hubs | `azureeventhub` | ✓ |
| Microsoft Azure OpenAI | `azureopenai` | |
| Microsoft Azure Service Bus | `azureservicebus` | ✓ |
| Microsoft Dynamics 365 Finance | `msdynamicsfando` | |
| Microsoft Dynamics 365 Sales | `msdynamicscrmrest` | |
| Microsoft Entra ID | `azuread` | ✓ |
| Microsoft Excel Online | `msexcel` | ✓ |
| Microsoft Exchange | `msexchange` | ✓ |
| Microsoft OneDrive for Business | `msonedrive` | |
| Microsoft OneNote | `msonenote` | |
| Microsoft Power BI | `mspowerbi` | |
| Microsoft SharePoint | `mssharepoint` | ✓ |
| Microsoft Teams | `msteams` | ✓ |
| Microsoft To Do | `mstodo` | |
| Microsoft Viva Engage | `yammer` | ✓ |
| Milvus | `milvus` | |
| monday.com | `mondaydotcom` | ✓ |
| Oracle E-Business Suite | `oracleebs` | |
| Oracle HCM | `oraclehcm` | ✓ |
| Pinecone Vector DB | `pineconedb` | |
| Redis | `rediscache` | |
| Salesforce | `salesforce` | ✓ |
| Salesforce Account Engagement | `salesforceae` | |
| Salesforce Commerce Cloud | `sfcommerceclouddata` | ✓ |
| Salesforce Marketing Cloud | `salesforcemc` | |
| SAP Ariba | `sapariba` | |
| SAP OData | `sapodata` | |
| SAP S/4 HANA | `saps4hana` | ✓ |
| SAP SuccessFactors | `sapsuccessfactors` | ✓ |
| ServiceNow | `servicenow` | ✓ |
| Shopify | `shopify` | ✓ |
| Slack | `slack` | ✓ |
| Snowflake | `snowflake` | |
| Splunk | `splunk` | |
| Square | `square` | |
| SurveyMonkey | `surveymonkey` | ✓ |
| The Weather Company | `ibmtwc` | |
| Toggl Track | `toggltrack` | ✓ |
| Trello | `trello` | |
| Twilio | `twilio` | |
| UKG | `kronos` | |
| Vespa | `vespa` | |
| WordPress | `wordpress` | |
| Workday | `workday` | |
| Wrike | `wrike` | ✓ |
| Wufoo | `wufoo` | ✓ |
| Yapily | `yapily` | |
| Zendesk Service | `zendeskservice` | ✓ |
| Zoho Books | `zohobooks` | ✓ |
| Zoho CRM | `zohocrm` | ✓ |
| Zoho Inventory | `zohoinventory` | |
| Zoho Recruit | `zohorecruit` | ✓ |

#### ApplicationConnector INPUT nodes require a separate `*event` connector

Before authoring any `ComIbmApplicationConnectorInput_*` node, verify that
`loopback-connector-<type>event` exists in
`<ACE>/server/nodejs_all/node_modules/@ibm-app-connect/`. Event/input support
ships as a **separate package** from the base connector; without it the flow
packages, deploys and reports `BIP2269I ... started successfully`, then fails in a
retry loop (`TypeError: i.getModel(...).subscribe is not a function`,
`BIP5073E Failed to establish connection`) and emits nothing.

The **"Has Input node" column in the table above is design-time only** — the
msgnode exists and the Toolkit offers the node. It does not mean the node runs.
Runtime-verified: LDAP is marked with an Input node and has no `ldapevent`
package, so its input node cannot work. See `examples/ldap/README.md`.

#### MQTT publish/subscribe — everything is a node property

Nodes (connector family, both `connectorName="MQTT"`):
`com_ibm_connector_mqtt_ComIbmOutput` (publish) and
`com_ibm_connector_mqtt_ComIbmEventInput` (subscribe), defined in
`tools/plugins/MQTTNodes_<version>.jar` under `com/ibm/connector/mqtt/`.

```xml
<nodes xmi:type="com_ibm_connector_mqtt_ComIbmOutput.msgnode:FCMComposite_1" ...
       connectorName="MQTT" clientId="acemqttpub" topicName="ace/mqtt/orders"
       hostName="localhost" port="1883" qos="0" useSSL="false"/>
```

Mandatory: `clientId`, `topicName`, `hostName`, `port` (default 1883), `qos`,
`useSSL` (default false). `securityIdentity` optional; the EventInput also takes
`messageDomainProperty`. Subscriber metadata arrives at
`LocalEnvironment.MQTT.Input` (`Topic`, `QualityOfService`, `Duplicate`, `Retained`).

**Keep `clientId` alphanumeric.** Mosquitto accepts anything, but IBM MQ's own
MQTT broker (MQ Telemetry / MQXR) maps the clientId onto an MQ object name, where
`-` and other punctuation are illegal — a hyphenated id like `ace-mqtt-pub` is
rejected at connect (`CONNACK 2 identifier rejected` / `BIP4311E Invalid client
ID`). Use `acemqttpub` so the flow is portable across brokers.

**No broker-side objects and no policy are required** — the direct opposite of MQ
pub/sub, where no node has a topic property at all. `ComIbmMQTTPublishPolicyType`/
`ComIbmMQTTSubscribePolicyType` exist in `Policy.xsd` (credential type
`mqtt: --username --password`) if the connection should be externalised.

The runtime registry lists `ComIbmMQTTPublishNodeType`/`ComIbmMQTTSubscribeNodeType`,
but **no such `.msgnode` definitions exist** — those names are not usable.

See `examples/mqtt/`.

#### Built-in node definitions: read them from the Toolkit plugin jar

Every built-in node's `.msgnode` definition (139 of them) is inside
`<ACE>/tools/plugins/com.ibm.etools.mft.ibmnodes.definitions_<version>.jar`.
Unzip it to get authoritative attribute names, mandatory flags (`lowerBound="1"`),
defaults and terminals — the same way connector node definitions are read from
`server/nodejs_all/node_modules/@ibm-app-connect/ace-connector-ui-data/dist/`.
Use this instead of guessing or reverse-engineering bytecode.

#### MQ publish/subscribe is configured in MQ, not on the nodes

- `ComIbmMQOutput` has **no topic attribute** — publish by pointing `queueName` at
  a `QALIAS` with `TARGTYPE(TOPIC)`.
- `ComIbmMQInput` has **no subscription attribute** — subscribe with an
  administrative `DEFINE SUB ... DEST(queue)` and read that queue.
- `ComIbmPublication` takes its topic from the message:
  `SET OutputRoot.Properties.Topic = '...'`.
- Admin subscriptions are **durable by definition**; non-durable subscriptions are
  not achievable with built-in nodes.

See `examples/mqpubsub/` for both publish routes plus the MQSC definitions.

### Connector Request node general rules

> **Finding the right connector guide:** read `ConnectorIndex.md` — it maps every supported connector to its guide file and states whether it is runtime-proven or reference-only.

For **every** `ComIbmApplicationConnectorRequest_*` node, you **MUST**:
1. Set `schemaPrefix="gen/<FlowName>.<ConnectorLabel>_Request"` where `<ConnectorLabel>` matches the connector `.md` filename without extension (e.g. `AmazonS3` for `AmazonS3.md`).
2. Create two JSON schema files in the `gen/` subdirectory of the Application project:
   - `<FlowName>.<ConnectorLabel>_Request.request.schema.json`
   - `<FlowName>.<ConnectorLabel>_Request.response.schema.json`

   **Each file MUST contain at least `{}`. Do NOT leave them empty.** An empty
   file passes `ibmint package` AND `mqsicreatebar -cleanBuild`, then fails at
   runtime with `BIP5753E: ... The document is empty` and the application will
   not start. (Runtime-verified 2026-09-06; earlier revisions of this rule said
   to create empty files, which was wrong.)
3. Set `policyUrl="{<PolicyProjectName>}:<PolicyName>"`. Read the connector's `.md` file for the policy XML example and the allowed `displayName`/`action`/`businessObject` combinations. Read `PolicyProject.md` for Policy Project scaffolding rules.

   **Where to find connector docs:**
   - Runtime-proven connectors (AmazonS3, Box, Dropbox, GitHub, GitLab, GoogleCloudStorage, IBMCloudant, Jenkins, Jira, MicrosoftAzureBlobstorage, MicrosoftExcelOnline, MicrosoftSharePoint, Redis, Salesforce, ServiceNow, Slack): root-level `<ConnectorName>.md` files in this skill.
   - All other connectors (92 additional): `connectors/<connectorname>.md` in this skill. These are documented-not-runtime-proven; the general rules above still apply.

#### Connector actions: which ones can be hand-authored

Connector actions split into two classes, and the connector's own model JSON says
which before you write any code —
`<ACE_INSTALL>/server/nodejs_all/node_modules/@ibm-app-connect/loopback-connector-<name>/lib/models/<businessObject>.json`,
look at the interaction you intend to use:

| Class | Model signature | Where the values go | Hand-authorable? |
|---|---|---|---|
| **Body-driven** | interaction has `requestProperties` | message body, set in ESQL, with `dataLocation="$Body"` | **Yes** |
| **Filter-driven** | interaction has only `filterSupport` | a where clause / limit in a `<filter>` element | **Yes** — via `<filter>`, never the body |

Check this **first**. Choosing a filter-driven action means the flow will build,
deploy and start cleanly and then fail (or silently return one record) at
runtime. Verified across five Amazon S3 actions with no exceptions; see
`AmazonS3.md` for the evidence.

#### Parent connector properties (`<connectorProperty/>`)

Values the connector treats as *parent* properties are supplied by an
undocumented child element of the request node, not by ESQL. It is an unbounded
table, the same family of encoding as the DatabaseRetrieve grid:

```xml
<nodes xmi:type="ComIbmApplicationConnectorRequest_<suffix>.msgnode:FCMComposite_1" ... >
  <translation xmi:type="utility:ConstantString" string="my_request_node"/>
  <connectorProperty propertyName="bucketName" displayName="Bucket name"
                     propertyValue="my-bucket" type="string" displayValue="my-bucket"/>
</nodes>
```

Row fields: `propertyName`, `displayName`, `propertyValue`, `type`, `displayValue`.
These reach the connector as its `query` object.

**Parent properties go in exactly one place.** If the node carries a
`<connectorProperty/>` row for a value, that value must **not** also appear in
the message body — the runtime strips parent properties from the body and
rejects duplicates with `["is not allowed to have the additional property
\"<name>\""]`. If the node has no such row, the value belongs in the body.

**Actions can be BOTH classes.** An interaction declaring `requestProperties`
*and* `filterSupport` needs a body *and* a `<filter>` (runtime-verified with
Amazon S3 `UPSERTWITHWHERE`).

#### Connector retrieves: wire `OutTerminal.noData`
   Connector Request nodes have a **fourth terminal, `OutTerminal.noData`**, and
   a zero-result `RETRIEVE*` routes to it. Unwired, an empty result set becomes
   an exception — `BIP2230E` + `BIP9975E: No documents found`, surfacing over
   HTTP as a 404 rather than an empty response. Wire it to a Compute that returns
   an empty collection. Proven on Slack (`examples/slack/`); assume it applies to
   every connector retrieve.

#### Connector object/action contracts: read the connector's own model
   The authoritative source is not the docs and not any XSD:
   ```
   server/nodejs_all/node_modules/@ibm-app-connect/loopback-connector-<name>/
     overrides/objects.json     <- objects and their interactions (actions)
     lib/models/<object>.json   <- per-interaction requestProperties.mandatory,
                                   responseProperties.included, filterSupport
     descriptors/<name>.json    <- credential fields per authenticationMethod
   ```
   Read `filterSupport` **before** building a retrieve flow — a `mandatory`
   queryable field can mean the action maps to an API you cannot reach (Slack's
   `message`/`RETRIEVEALL` requires `query`, i.e. Slack search, which rejects bot
   tokens entirely).

#### Connector `CREATE` needs its request schema file
   A `CREATE` action requires `gen/<schemaPrefix>.request.schema.json` to exist
   or the flow will not start (`BIP9958E`, naming the path). A `RETRIEVEALL` does
   not. Either way the file must contain at least `{}` — zero bytes gives
   `BIP5753E` at runtime.

#### Connector `CREATE`: `OBJECT_NAME` is the parent discriminator
   Where an interaction's properties include `OBJECT_NAME`/`OBJECT_ID`, set
   **`OBJECT_NAME`** in the request body — the connector rejects the request
   without it even when `OBJECT_ID` is present:
   `BIP9937E ... 'Parent discriminator connector property OBJECT_NAME - not found
   in body or filter'`. These are body properties, not `<connectorProperty/>`
   rows.

#### Filters (`<filter>` is an ELEMENT, not the `filter=""` attribute)

Retrieve-style actions take their page size — and, for other actions, their where
clause — from a `<filter>` child element of the request node. The empty
`filter=""` attribute is not this encoding and does nothing:

```xml
<nodes xmi:type="ComIbmApplicationConnectorRequest_<suffix>.msgnode:FCMComposite_1" ... >
  <filter>
    <queryProperties limit="15" allowTruncation="true"/>
  </filter>
  <translation xmi:type="utility:ConstantString" string="my_request_node"/>
</nodes>
```

**Omitting `<filter>` makes a RETRIEVEALL return exactly ONE record.** The
connector defaults its page size to 1 when no filter object exists
(`s = c ? (s = c.limit, delete c.limit) : s = 1`), after fetching everything from
the backend and truncating. Always set an explicit `limit` on retrieve actions.

The **where-clause** form, for actions that filter on a field:

```xml
<filter>
  <filterElementObject type="where">
    <filterElementArray type="and">
      <connectorPropertyRef propertyName="bucketName" compareAction=""/>
      <filterProperty propertyName="Key" displayName="Object name"
                      propertyValue="[[$Environment/myKey]]" compareAction=""/>
    </filterElementArray>
  </filterElementObject>
</filter>
```

`propertyValue="[[$Environment/...]]"` is a **message-tree reference** — populate
it in ESQL upstream (`SET Environment.myKey = ...`). A literal value works too.
The message body is NOT used to carry values for filter-driven actions.

Neither `queryProperties` nor `filterElementObject` appears in any msgnode
definition or product schema — both are written by the Toolkit and parsed by the
runtime, so they cannot be derived from the product's own metadata.

**Trap — `<requestMap>` templates are literals.** If a request is built in the
Toolkit graphically the node gains `mappingMode="jsonmap"` and a
`<requestMap map="..."/>` row. Inside that JSON mapping, `"template"` is a
**literal string**, not the `[[$Environment/...]]` reference syntax used by
`<filterProperty/>`. Putting a path there silently sends the path itself as the
value — HTTP 200, plausible response, wrong data. Prefer building requests in
ESQL unless the mapping syntax has been runtime-verified.

#### Credentials for connector policies

`mqsicredentials --help` prints an authoritative table of the credential type and
required properties for **every** supported connector. Consult it instead of
guessing; e.g. `amazons3: --secret-access-key <arg> --access-key-id <arg>`.

### Extended node rules

#### Subflow nodes
   - A subflow file follows the same root structure as any other msgflow file but contains `eflow:FCMSource` and `eflow:FCMSink` nodes. The subflow's `nsURI` and `nsPrefix` are set to its filename (e.g. `copy_msg_headers.msgflow`).
   - A subflow must not be just Input wired to Output — include at least a Passthrough node (`ComIbmPassthru.msgnode:FCMComposite_1`) between them if no other content was requested.
   - **Shared library placement:** a subflow inside a Shared Library **must not** go in the project root (default broker schema). Place it in a named subdirectory — that subdirectory name becomes the broker schema.
   - To reference a subflow from a parent flow:
     1. Add `xmlns:<subflowName>.msgflow="<subflowName>.msgflow"` to the parent's root `<ecore:EPackage>` element.
     2. Add a node with `xmi:type="<subflowName>.msgflow:FCMComposite_1"` and `subflowImplFile="<subflowName>.msgflow"`.
     3. Into the subflow: `targetTerminalName="InTerminal.Input"`. Out of the subflow: `sourceTerminalName="OutTerminal.Output"`. Note the capital I/O — these differ from regular node terminals.
     4. Label the subflow node with the subflow's name.
   - **Subflow in a Shared Library (cross-library reference):** the xmi:type in the parent `.msgflow` must include the broker schema name. For a subflow `MySubflow.subflow` in schema `MySchema` inside library `MyLib`: `xmi:type="MySchema/MySubflow.subflow:FCMComposite_1"`. See `NodeTypes.md` for the full broker schema format.
   - The ESQL module naming convention for a Compute node inside a subflow is `<subflowName>_Compute`, in a file named `<subflowName>.esql`.

#### Kafka nodes (runtime-proven)

**Use the connector-family node types. There are two Kafka node families and
only one of them is usable:**

| Use this (Toolkit palette) | NOT this (legacy) |
|---|---|
| `com_ibm_connector_kafka_ComIbmOutput.msgnode` | ~~`ComIbmKafkaProducer`~~ |
| `com_ibm_connector_kafka_ComIbmEventInput.msgnode` | ~~`ComIbmKafkaConsumer`~~ |
| `com_ibm_connector_kafka_ComIbmRequest.msgnode` | ~~`ComIbmKafkaRead`~~ |

Both families are registered in the runtime and **both will run**, but the
legacy `ComIbmKafka*` nodes **fail to build in the ACE Toolkit**, so a flow using
them cannot be maintained by anyone opening it in the IDE. `ibmint package` and
`mqsicreatebar -cleanBuild -deployAsSource` on the connector family come back
clean (verified: 0 markers). The connector nodes all carry
`connectorName="Kafka"`.

> **`-deployAsSource` is required for any app with connector nodes.** They cannot
> be compiled to CMF. Without the flag `mqsicreatebar` reports **zero**
> `Problem N:` lines and still writes a BAR containing only `META-INF` — check
> that `<APP>.appzip` is actually in the archive before believing a clean result.

Both families share `server/connectors/kafka/connectorkafka.jar`, so the property
names and LocalEnvironment paths below are identical for either.

```xml
<nodes xmi:type="com_ibm_connector_kafka_ComIbmOutput.msgnode:FCMComposite_1" ...
       connectorName="Kafka" topicName="ace.demo" clientId="ace-producer"
       policyUrl="{KAFKA_DEMO_POLICIES}:LocalKafka"
       useClientIdSuffix="true" acks="1" timeout="60"
       validateMaster="inherit" validateFailureAction="exception" serializationMode="Default"/>

<nodes xmi:type="com_ibm_connector_kafka_ComIbmEventInput.msgnode:FCMComposite_1" ...
       connectorName="Kafka" topicName="ace.demo" bootstrapServers="localhost:9092"
       groupId="ace-demo-group" clientId="ace-consumer" initialOffset="earliest"
       enableAutoCommit="true" useSyncCommit="true" useClientIdSuffix="true"
       connectionTimeout="15" sessionTimeout="10" receiveBatchSize="1"
       securityProtocol="PLAINTEXT" sslProtocol="TLSv1.2" messageDomainProperty="JSON"
       componentLevel="flow" additionalInstances="0" serializationMode="Default"/>

<nodes xmi:type="com_ibm_connector_kafka_ComIbmRequest.msgnode:FCMComposite_1" ...
       connectorName="Kafka" topicName="ace.demo" bootstrapServers="localhost:9092"
       partitionNumber="0" offset="0" notFoundAction="no match"
       connectionTimeout="5" outputDataLocation="$OutputRoot"
       resultDataLocation="$ResultRoot" copyLocalEnvironment="true"
       securityProtocol="PLAINTEXT" sslProtocol="TLSv1.2" messageDomainProperty="JSON"/>
```

**CRITICAL — the namespace URI is the node's PATH INSIDE ITS TOOLKIT PLUGIN JAR.**
That single rule explains every case: a `.msgnode` stored at the top level of a jar
uses just its filename as the URI (`xmlns:ComIbmMQInput.msgnode="ComIbmMQInput.msgnode"`),
while one stored under a package path uses that path. Connector nodes live under
`com/ibm/connector/<type>/`, hence the slashes:

| Node | Jar | Path in jar → URI |
|---|---|---|
| MQ Input, Compute, … | `com.ibm.etools.mft.ibmnodes.definitions_<v>.jar` | `ComIbmMQInput.msgnode` |
| Kafka | same jar | `com/ibm/connector/kafka/ComIbmOutput.msgnode` |
| MQTT | `MQTTNodes_<v>.jar` | `com/ibm/connector/mqtt/ComIbmOutput.msgnode` |

**To find any node's URI:** locate its `.msgnode` inside `<ACE>/tools/plugins/*.jar`
and use the archive-internal path verbatim. Get it wrong and the flow still
packages, deploys and RUNS, but the Toolkit reports
`Message node "..." cannot be located` plus a terminal error per connection:

```xml
<!-- prefix uses underscores, URI uses SLASHES -->
xmlns:com_ibm_connector_kafka_ComIbmEventInput.msgnode="com/ibm/connector/kafka/ComIbmEventInput.msgnode"
xmlns:com_ibm_connector_kafka_ComIbmOutput.msgnode="com/ibm/connector/kafka/ComIbmOutput.msgnode"
xmlns:com_ibm_connector_kafka_ComIbmRequest.msgnode="com/ibm/connector/kafka/ComIbmRequest.msgnode"
```

Built-in nodes repeat the name identically
(`xmlns:ComIbmCompute.msgnode="ComIbmCompute.msgnode"`), so do NOT extrapolate
that rule to connector nodes.

**`bootstrapServers` is a mandatory NODE property even when a policy supplies it.**
Omit it and the Toolkit reports `Unset mandatory property "Bootstrap servers"`,
though the flow runs fine. Set it on the node AND attach the policy; the policy
wins at runtime.

- **`notFoundAction` on the Request node is MANDATORY** — omit it and the flow
  will not start (`BIP3882E: The value 'NULL' supplied for property
  'notFoundAction' ... is invalid`). Valid values: `latest`, `earliest`,
  `exception`, and **`no match`** — note the space. A miss is propagated on
  terminal `OutTerminal.noMatch`.
- **`initialOffset`** on the EventInput node controls `auto.offset.reset`. The
  default is `latest`, so a message published while the consumer group is still
  rebalancing after server start is never delivered — it looks like a broken flow.
  Set `initialOffset="earliest"` when testing.
- **Metadata subtree differs per node**, and every field is CHARACTER, not INTEGER:
  EventInput publishes `LocalEnvironment.Kafka.Input`, Request publishes
  `LocalEnvironment.Kafka.Read`; both carry `topicName`, `partition`, `offset`.
- **Connection: inline attributes or a Kafka policy**, both runtime-proven.
  Attach with `policyUrl="{PolicyProject}:PolicyName"`. Policy attributes come
  from `common/schemas/Policy/Policy.xsd` (`ComIbmKafkaPolicyType`):
  `bootstrapServers`, `securityProtocol`, `sslProtocol` required; `saslMechanism`
  and `securityIdentity` optional.
- **SASL:** `securityProtocol="SASL_PLAINTEXT"`, `saslMechanism="PLAIN"`,
  `securityIdentity="<credentialName>"` in the policy, plus
  `mqsicredentials --credential-type kafka --credential-name <name> --username <u>
  --password <p>`. Runtime-proven end to end.

#### HTTP Input node
   - `URLSpecifier` attribute sets the URL path suffix (e.g. `URLSpecifier="/simple/proxy"`). This is required — the XSD field label is "Path to URL suffix". Do NOT use `path=` for this.
   - To parse the incoming body as a specific domain, set `messageDomainProperty="JSON"` (or `"XMLNSC"`, `"BLOB"`, etc.). Without this attribute, the default domain is used.
   - A typical HTTP proxy flow is: HTTP Input → HTTP Request → HTTP Reply.
   - ESQL pattern for JSON input/output in a Compute node:
     ```sql
     -- Read from incoming JSON body
     DECLARE myField CHARACTER InputRoot.JSON.Data.fieldName;

     -- Set the HTTP response content type
     SET OutputRoot.Properties.ContentType = 'application/json';

     -- Build the JSON response tree
     SET OutputRoot.JSON.Data.responseField = myField;
     SET OutputRoot.JSON.Data.status        = 'success';
     ```
     ASBITSTREAM serialises a parsed message domain tree to raw bytes (BLOB). The second argument is the CCSID (1208 = UTF-8):
     ```sql
     DECLARE rawInput BLOB ASBITSTREAM(InputRoot.JSON, 1208);
     SET OutputRoot.JSON.Data.echo = CAST(rawInput AS CHARACTER CCSID 1208);
     ```

#### MQ Input node — message domain
   - To parse the incoming MQ message body as a specific domain, set `messageDomainProperty="XMLNSC"` (or `"JSON"`, `"BLOB"`, etc.) on the node. This maps to the **Input Message Parsing** tab in the toolkit.
   - **NEVER** use `messageDomain=` — that attribute maps to the Basic tab and does not set the parser.

#### HTTP Request node
   - `URLSpecifier` attribute **MUST** be set to the full target URL. Omitting it causes a "Unset mandatory property" error.
   - **MUST** include `httpVersion="1.1"` — HTTP 1.0 must never be used.
   - **MUST** include `protocol="TLS"` — SSL must never be used; TLS 1.2 minimum is required.
   - To parse the response body as a specific domain, set `messageDomainProperty="XMLNSC"` (or `"JSON"` etc.) — the same attribute used on input nodes. **NEVER** use `responseDomainProperty=`.
   - `protocol="TLS"` is safe on a plain `http://` target — it selects the SSL/TLS protocol *if* the connection is HTTPS and does not force HTTPS. Runtime-verified against an `http://` backend: request succeeds, no warning. So there is never a reason to omit it.
   - For a **passthrough** flow (WSInput → WSRequest → WSReply, body relayed unchanged), use `messageDomainProperty="BLOB"` — it relays the payload byte-for-byte instead of parsing and re-serialising it. Runtime proof: `HTTP_PASSTHRU_APP`.
   - ⚠️ **None of these three attributes are enforced by the runtime.** A WSRequest node missing all of `httpVersion`, `protocol`, and `messageDomainProperty` still returns a correct HTTP 200 with the body relayed. A green smoke test is therefore **not** evidence of conformance — the only way to verify is to read the msgflow XML. Audit node attributes separately from behaviour.
   - Minimal correct example:
     ```xml
     <nodes xmi:type="ComIbmWSRequest.msgnode:FCMComposite_1" xmi:id="FCMComposite_1_2"
         location="400,140"
         URLSpecifier="http://backend.example.com/api/endpoint"
         httpVersion="1.1"
         protocol="TLS"
         messageDomainProperty="XMLNSC">
       <translation xmi:type="utility:ConstantString" string="http://backend.example.com/api/endpoint"/>
     </nodes>
     ```

#### Compute node
   - **MUST** have a `computeExpression` attribute: `esql://routine/#<ModuleName>.Main`
   - **Only set `computeMode`** when the ESQL actually modifies `OutputLocalEnvironment` or `OutputDestination`. If the module only reads/writes `OutputRoot`, **omit `computeMode` entirely** — the default is correct.
     - `computeMode="destinationAndMessage"` — ESQL modifies both `OutputRoot` and `OutputLocalEnvironment`/`OutputDestination` (e.g. setting HTTP status code AND building the response body).
     - `computeMode="localEnvironment"` — ESQL modifies only `OutputLocalEnvironment`.
   - **NEVER** set `computeMode="destinationAndMessage"` on a module that only builds the message. This was a common past mistake.
   - ESQL module name convention: `<FlowName>_Compute`, file named `<FlowName>.esql`.
   - Standard ESQL pattern to copy Properties, MQMD, and body (domain-agnostic):
     ```sql
     CREATE COMPUTE MODULE <FlowName>_Compute
         CREATE FUNCTION Main() RETURNS BOOLEAN
         BEGIN
             SET OutputRoot.Properties = InputRoot.Properties;
             SET OutputRoot.MQMD       = InputRoot.MQMD;
             DECLARE bodyRef REFERENCE TO InputRoot.*[<];
             SET OutputRoot.{FIELDNAME(bodyRef)} = bodyRef;
             RETURN TRUE;
         END;
     END MODULE;
     ```
     `InputRoot.*[<]` copies whichever body domain is present (XMLNSC, BLOB, MRM, JSON, etc.) without needing to know the parser upfront. Do NOT use `InputRoot.*[LAST]` — deprecated in ACE ESQL and will produce a parser warning.

#### File Input / File Output nodes
   These fail *silently* more often than any other node type: all of the mistakes below package and deploy with a clean exit code, so `ibmint package` success proves nothing about a File flow. Runtime proof: `FILE_IO_APP`.
   - **Directories MUST be absolute.** `inputDirectory` / `outputDirectory` accept no relative form — a relative `"data/in"` is rejected at startup with `BIP3333E: ... cannot resolve the relative file path`, and the input node never starts (`BIP3332E`). There is no project-relative or work-dir-relative resolution; the flow runs from the server work dir with nothing to anchor against.
   - **Naming the output file from ESQL requires `computeMode="destinationAndMessage"`** on the Compute node that sets it. Under the default `computeMode="message"` the `OutputLocalEnvironment` tree is discarded, FileOutput receives an empty filename, and the flow fails with `BIP3325E: ... cannot use the directory '<dir>' for file name ''`. The input message is then retried to the limit and backed out — so **nothing is written and the input file disappears**, which looks exactly like the flow never triggered. This is the general `computeMode` rule (see Compute node) in its most invisible form.
   - **The original filename is `InputLocalEnvironment.File.Name`.** `InputLocalEnvironment.ComIbmFileInput.Response.FileName` is *not* a real path — it parses fine but always resolves to NULL, so a `CASE WHEN origName IS NOT NULL` guard silently takes its ELSE branch and every output gets the same constant name. Symptom: correct file content, wrong (unchanging) filename.
   - Set the output name via `SET OutputLocalEnvironment.Destination.File.Name = ...`.
   - **`BIP3316W` at initialisation is expected, not a fault.** "File node '<label>' has no valid filename specified as property ''" only means no filename *node property* is set — correct when the name comes from LocalEnvironment. Read the two codes together: `BIP3316W` at init **+** `BIP3325E` at runtime = the LocalEnvironment name isn't arriving (fix `computeMode`); `BIP3316W` alone with files appearing in the output directory = working as designed.
   - **Never put a path in a node label.** BIP messages quote the label, so a node labelled `/out` still reports `File node '/out'` after its directory has changed — actively misleading during diagnosis. Label by role: `read_input_files`, `write_processed`, `write_error`.

#### Route node
   - Requires `distributionMode`: `"first"` (mutually exclusive routing) or `"all"` (route to all matches).
   - One `<outTerminals terminalNodeID="<name>" dynamic="true" label="<name>"/>` per dynamic output terminal. The fixed `default` terminal does NOT need an `<outTerminals>` declaration.
   - One `<filterTable filterPattern="<xpath>" routingOutputTerminal="<terminalName>"/>` per routing rule. Use `$Root/...` for the message tree and `$LocalEnvironment/...` for local environment. Note: `>` must be XML-escaped as `&gt;`.
   - Connections FROM the Route node: dynamic terminal names used directly as `sourceTerminalName` (no `OutTerminal.` prefix). Default terminal: `sourceTerminalName="OutTerminal.default"`.
   - Example:
     ```xml
     <nodes xmi:type="ComIbmRoute.msgnode:FCMComposite_1" xmi:id="FCMComposite_1_2" location="400,200" distributionMode="first">
       <outTerminals terminalNodeID="highPriority" dynamic="true" label="highPriority"/>
       <outTerminals terminalNodeID="mediumPriority" dynamic="true" label="mediumPriority"/>
       <translation xmi:type="utility:ConstantString" string="route_by_priority"/>
       <filterTable filterPattern="$Root/MQMD/Priority &gt; 6" routingOutputTerminal="highPriority"/>
       <filterTable filterPattern="$Root/MQMD/Priority &gt; 3" routingOutputTerminal="mediumPriority"/>
     </nodes>
     ```
     ```xml
     <connections ... sourceNode="FCMComposite_1_2" sourceTerminalName="highPriority"       targetTerminalName="InTerminal.in"/>
     <connections ... sourceNode="FCMComposite_1_2" sourceTerminalName="mediumPriority"     targetTerminalName="InTerminal.in"/>
     <connections ... sourceNode="FCMComposite_1_2" sourceTerminalName="OutTerminal.default" targetTerminalName="InTerminal.in"/>
     ```

#### REST request nodes are spec-driven
   - `definitionFile` (a **plain filename relative to the app root**) and
     `operationName` (an `operationId` from that spec) are mandatory with no
     defaults — this is why a hand-authored REST node will not build. Host,
     scheme, `basePath` and the HTTP verb all come from the document; **no URL
     goes in the flow**. `baseURL` overrides the host.
   - `definitionType` is `swagger_20` or `openapi_3` (not `openapi_30`). Plain
     string, so a wrong value is not caught by validation.
   - The msgnode's `name` property looks mandatory (`lowerBound="1"`, no default)
     but is not — proven flows omit it.
   - Parameters are a child **element** in the repeated form, NOT the XSD's
     nested `<ParametersTableRow>`:
     ```xml
     <parameters name="status" type="query" expression="$Body/Data/status"/>
     ```
     `type` is `query`/`path`/`header`; `expression` is an XPath over the message
     assembly.
   - Response metadata: sync → `LocalEnvironment.WrittenDestination.REST`
     (`URL`, `Method`, `StatusCode`, `TotalRequestTime`); async →
     `LocalEnvironment.REST.Response`. The async response flow does NOT see
     `WrittenDestination.REST`.
   - `error` (HTTP error status, body at `errorDataLocation`) and `failure` (node
     exception) are different terminals.
   - The async pair is joined by `asyncResponseCorrelator` == `asyncRequestCorrelator`,
     not by a wire; `RESTAsyncResponse` is an input node with no `in` terminal, so
     a correct pair looks disconnected. The HTTP reply identifier survives the hop.

#### Filter node
   - `filterExpression="esql://routine/#<Module>.Main"`, and the ESQL module is
     **`CREATE FILTER MODULE`** — not `CREATE COMPUTE MODULE`.
   - **Use `Root`, not `InputRoot`.** A Filter node has no output message, so no
     `Input*`/`Output*` correlation names exist. In scope: `Root`, `Body`,
     `Properties`, `Environment`, `LocalEnvironment`, `ExceptionList`,
     `DestinationList`. Using `InputRoot` fails at DEPLOY time with `BIP9318E`
     + `BIP2432E` and stops the **whole application**, not just that flow.
   - Terminals: `OutTerminal.true`, `OutTerminal.false`, `OutTerminal.unknown`,
     `OutTerminal.failure`. `unknown` is ESQL three-valued logic — a comparison
     against a missing field is UNKNOWN, not FALSE — so wire it or guard with
     `COALESCE`.

#### RouteToLabel + Label nodes
   - RouteToLabel has `InTerminal.in` and `OutTerminal.failure` **only — no
     `out`**. Label has `OutTerminal.out` **only — no `in`**. They are never
     wired to each other; the runtime jumps by name.
   - `mode="routeToFirst"` or `"routeToLast"` selects **one** entry from the list.
   - The list is `LocalEnvironment.Destination.RouterList.DestinationData` — a
     structure that appears in NO product schema (`LocalEnvironment.schema.json`
     types `RouterList` as a bare object):
     ```sql
     SET OutputLocalEnvironment.Destination.RouterList.DestinationData[1].labelName = 'alpha';
     SET OutputLocalEnvironment.Destination.RouterList.DestinationData[2].labelName = 'beta';
     ```
   - The Compute writing it needs `computeMode="destinationAndMessage"`.
   - An empty or absent list raises `BIP4256E` ("unable to locate a 'labelName'
     element in the local environment") — it does not fall through.

#### FlowOrder node
   - No properties. Terminals `OutTerminal.first`, `OutTerminal.second`,
     `OutTerminal.failure`. The entire `first` branch completes before `second`
     begins, and both receive the same message — so put a reply node on one
     branch only.

6. **Create an ESQL file**
   - If the message flow contains a Compute node then create an associated ESQL file in the Application project

   #### REFERENCE variables and tree navigation

   - Declare `REFERENCE` variables for any path accessed more than once. Navigation is O(n) per access; a reference is a constant-time pointer.
     ```sql
     DECLARE orderRef REFERENCE TO InputRoot.XMLNSC.Order;
     -- now use orderRef.LineItem, orderRef.Total, etc. — no re-navigation
     ```
   - `DECLARE ref REFERENCE TO someNode` without an initial target is valid — the reference starts unset and can be positioned with `MOVE`.

   #### MOVE statement — the preferred traversal mechanism

   Use `MOVE` to reposition a reference in the message tree without allocating a new variable. Always check success with `LASTMOVE()`.

   | Form | Effect |
   |---|---|
   | `MOVE ref FIRSTCHILD;` | Descend to first child |
   | `MOVE ref NEXTSIBLING;` | Advance to next sibling (any name/type) |
   | `MOVE ref NEXTSIBLING NAME 'Item';` | Advance to next sibling named `Item` |
   | `MOVE ref NEXTSIBLING REPEAT TYPE NAME;` | Advance to next sibling with same name and type |
   | `MOVE ref TO InputRoot.XMLNSC.Order;` | Jump to a specific path |
   | `MOVE ref PARENT;` | Move up to parent |

   **`LASTMOVE(ref)`** returns `TRUE` if the previous MOVE succeeded (the reference is valid). Use it as a loop guard and for existence checks — it is cheaper than `CARDINALITY`.

   #### Iterating over repeating elements — use MOVE NEXTSIBLING, not index notation

   Array subscript notation (`Item[i]`) forces ESQL to walk the tree from the root on each access. For N elements this causes O(N²) traversals. `MOVE NEXTSIBLING` is O(N) — **50–500× faster** on real payloads.

   **Avoid (O(N²) — index notation):**
   ```sql
   DECLARE i INTEGER 1;
   DECLARE size INTEGER CARDINALITY(InputRoot.XMLNSC.Order.Item[]);
   WHILE i <= size DO
       SET OutputRoot.XMLNSC.Result.Item[i].Price = InputRoot.XMLNSC.Order.Item[i].Price;
       SET i = i + 1;
   END WHILE;
   ```

   **Preferred (O(N) — REFERENCE + MOVE):**
   ```sql
   DECLARE inputRef  REFERENCE TO InputRoot.XMLNSC.Order.Item[1];
   WHILE LASTMOVE(inputRef) DO
       CREATE LASTCHILD OF OutputRoot.XMLNSC.Result TYPE Name NAME 'Item';
       DECLARE outputRef REFERENCE TO OutputRoot.XMLNSC.Result.Item[<];
       SET outputRef.Price = inputRef.Price;
       MOVE inputRef NEXTSIBLING REPEAT TYPE NAME;
   END WHILE;
   ```

   For a `FOR` loop over a repeating field the syntax is even simpler:
   ```sql
   FOR item AS InputRoot.XMLNSC.Order.Item[] DO
       -- item is an implicit REFERENCE, no MOVE needed
       SET OutputRoot.XMLNSC.Result.Total = OutputRoot.XMLNSC.Result.Total + item.Price;
   END FOR;
   ```

   #### CARDINALITY — specific rules

   - **Do NOT** use `CARDINALITY` as the loop limit when the loop body also uses index notation — double penalty.
   - **Do NOT** use `CARDINALITY` to test field existence — use `LASTMOVE` instead (no tree walk required).
   - **Do NOT** use `CARDINALITY` on large unparsed files — it may force a full parse and risk an abend.
   - **Correct** use: compute array size **once** before a loop, into an `INTEGER` variable.
     ```sql
     DECLARE arraySize INTEGER CARDINALITY(InputRoot.XMLNSC.Order.Item[]);
     DECLARE i INTEGER 1;
     WHILE i <= arraySize DO
         -- ... index access only when no alternative ...
         SET i = i + 1;
     END WHILE;
     ```

   #### Dynamic field inspection — FIELDNAME, FIELDTYPE, FIELDVALUE

   Use these functions when the field name or type is not known at coding time:
   - `FIELDNAME(ref)` — returns the name of the field the reference points to (e.g. `'XMLNSC'`, `'Item'`).
   - `FIELDTYPE(ref)` — returns the type (e.g. `Name`, `Value`, `NameValue`).
   - `FIELDVALUE(ref)` — returns the scalar value of the field as a generic value.
   - `{FIELDNAME(ref)}` syntax — embeds the dynamic name in a SET target:
     ```sql
     DECLARE bodyRef REFERENCE TO InputRoot.*[<];
     SET OutputRoot.{FIELDNAME(bodyRef)} = bodyRef;   -- copies body domain-agnostically
     ```

   #### String manipulation

   - `LENGTH`, `SUBSTRING`, `RTRIM`, `LTRIM`, and string concatenation (`||`) access individual bytes in the message tree and are CPU-intensive. Minimize their use.
   - Avoid repeating the same concatenation inside a loop. Store the intermediate result in a `CHARACTER` variable.
   - Prefer `REPLACE()` over building a new string by re-parsing — re-parsing forces a full serialise/parse cycle.
   - Prefer `CAST()` over string-building functions when converting between types.

   #### EVAL statement

   - `EVAL` is very expensive: the string is compiled and executed as a second ESQL statement at runtime. Avoid it in all but the most exceptional circumstances.

   #### PASSTHRU (database nodes)

   - Use native ESQL first (`SELECT`, `INSERT INTO`, `UPDATE`, `DELETE FROM`). Use `PASSTHRU` for what ESQL cannot express — DDL, vendor syntax such as Postgres `INSERT ... RETURNING`. Always pass values as `?` placeholders, never by concatenating strings.
   - Use host variables (`?`) for dynamic values so the database driver can reuse prepared statements:
     ```sql
     PASSTHRU('UPDATE PRICES SET price = ? WHERE company = ?',
              InputBody.Price, InputBody.Company);
     ```
   - Do NOT call stored procedures via `PASSTHRU` with `CALL` — use `CREATE PROCEDURE ... LANGUAGE DATABASE EXTERNAL NAME '...'` instead, which avoids a repeated PREPARE on each invocation.

   #### XML parser choice

   - `XMLNSC` is the most efficient XML parser in ACE/IIB. Prefer it over MRM or the older `XML` domain for XML messages.

   #### Branching and control flow

   - Avoid deeply nested `IF` statements. Use `ELSEIF` or `CASE WHEN` for multiple mutually exclusive conditions — the engine can exit early without evaluating remaining branches.
     ```sql
     -- Prefer CASE over chained IF-ELSEIF for clarity and performance
     SET outputType = CASE inputReport
         WHEN 'PDF' THEN 'P'
         WHEN 'DOC' THEN 'D'
         ELSE 'X'
     END;
     ```

   #### General efficiency rules

   - Combine `DECLARE` with initialization in a single statement — avoids an extra evaluation.
   - Make ESQL modules as concise as possible — fewer statements means less parser overhead.
   - Avoid multiple consecutive Compute nodes in a flow — each node boundary copies the full message tree. Combine logic into a single Compute node where possible.
   - Use `CREATE ... PARSE` in preference to serialising a copy of the logical tree when you need to re-parse a transformed body.
   - Ensure the proper use of `REFERENCE` vs `VALUE` in `SET` statements — setting a REFERENCE copies the pointer, not the subtree.

   #### ESQL reserved words — never use as variable or parameter names

   The words `out` and `in` are reserved in ESQL and will cause compile errors or unexpected behaviour if used as identifiers. Use descriptive names instead:

   | Avoid | Use instead |
   |---|---|
   | `out` | `outRef`, `outMsgRef`, `outOnlineRef`, `outWholesaleRef` |
   | `in` | `inRef`, `inMsg`, `inReq` |

   #### REFERENCE placeholder pattern — output tree

   You cannot declare a REFERENCE to an output node that does not exist yet. Declare the reference pointing to any valid existing node (e.g. `InputRoot`), create the output path with a `SET`, then `MOVE` the reference to the new node:

   ```sql
   DECLARE outRef REFERENCE TO InputRoot;              -- valid placeholder

   SET OutputRoot.JSON.Data.order.id = inRef.orderId;  -- creates the path
   MOVE outRef TO OutputRoot.JSON.Data.order;          -- reposition

   SET outRef.total = CAST(inRef.amount AS DECIMAL);   -- navigate from outRef
   ```

   #### Multi-source format detection with FIELDNAME

   When a single queue carries messages from multiple XML schemas, detect the source by inspecting the root element name:

   ```sql
   DECLARE rootName CHARACTER FIELDNAME(InputRoot.XMLNSC.*[1]);
   -- returns 'OnlineOrder' or 'WholesaleOrder' (local name without namespace)

   IF rootName = 'OnlineOrder' THEN
       CALL MapOnlineOrder(InputRoot.XMLNSC.ns_on:OnlineOrder, outRef);
   ELSEIF rootName = 'WholesaleOrder' THEN
       CALL MapWholesaleOrder(InputRoot.XMLNSC.ns_ws:WholesaleOrder, outRef);
   ELSE
       THROW USER EXCEPTION MESSAGE 2951 VALUES('Unrecognised root element: ' || COALESCE(rootName, 'NULL'));
   END IF;
   ```

   Use separate procedures for each source format to keep modules readable.

   #### Boolean ↔ Y/N flag conversion

   ```sql
   -- Boolean → Y/N (writing XML for a backend)
   SET xmlRef.ns:IncludeOrderHistory = CASE WHEN inReq.includeOrders = TRUE THEN 'Y' ELSE 'N' END;

   -- Y/N → Boolean (writing JSON from XML)
   SET outRef.marketingConsent = (prefRef.ns:MarketingOptIn = 'Y');
   ```

   #### Empty string → JSON null

   XML empty elements (`<Line2></Line2>`) produce an empty string in ESQL. Convert to JSON null explicitly:

   ```sql
   DECLARE line2 CHARACTER addrRef.ns:Line2;
   SET outRef.address.line2 = CASE WHEN line2 = '' THEN NULL ELSE line2 END;
   ```

   > For the XML→JSON step-by-step transformation guide (repeatability table, array/object creation, FIELDVALUE, index tracking), BROKER SCHEMA file placement rules, and ESQL validity guardrails: read `EsqlGuide.md`.

   #### Building JSON domain output

   To build a JSON body in OutputRoot:

   ```sql
   CREATE LASTCHILD OF OutputRoot DOMAIN 'JSON' NAME 'JSON';
   CREATE LASTCHILD OF OutputRoot.JSON NAME 'Data';
   CREATE LASTCHILD OF OutputRoot.JSON.Data NAME 'canonicalOrder';

   DECLARE outRef REFERENCE TO OutputRoot.JSON.Data.canonicalOrder;
   SET outRef.orderId = ...;
   ```

   For a flat structure a single `SET` to any leaf also creates the whole path automatically — no `CREATE` needed.

   #### Building XMLNSC output with namespace

   The first `SET` to a leaf creates the entire path including namespace-qualified elements. Declare the namespace alias, write the first field, then reposition a reference for subsequent fields:

   ```sql
   DECLARE ns_be NAMESPACE 'http://backend.example.com/customer/v3';
   DECLARE xmlRef REFERENCE TO OutputRoot;           -- placeholder

   SET OutputRoot.XMLNSC.ns_be:CustomerQuery.ns_be:Header.ns_be:CorrelationId = inReq.requestId;
   MOVE xmlRef TO OutputRoot.XMLNSC.ns_be:CustomerQuery;

   SET xmlRef.ns_be:Header.ns_be:SourceSystem = 'INTEGRATION_LAYER';
   SET xmlRef.ns_be:Header.ns_be:Timestamp    = CAST(CURRENT_TIMESTAMP AS CHARACTER FORMAT 'yyyy-MM-dd''T''HH:mm:ss''Z''');
   ```

   #### HTTP: forwarding LocalEnvironment to WSReply

   Any Compute node that feeds into a WSReply **MUST** copy `InputLocalEnvironment` first, otherwise WSReply cannot route the response back to the correct HTTP client:

   ```sql
   SET OutputLocalEnvironment = InputLocalEnvironment;
   SET OutputLocalEnvironment.Destination.HTTP.ReplyStatusCode = 500;
   ```

   #### DECLARE placement rules

   The placement of `DECLARE` statements depends on what is being declared:

   - **InputRoot references and simple variables** (`CHARACTER`, `INTEGER`, `DECIMAL`, etc.) — declare at the top of the `BEGIN...END` block, before any executable statement. The input message tree already exists so navigation is valid immediately.
   - **OutputRoot references** — MUST be declared *after* the output path has been created. Either a preceding `SET` that writes to that path, or a `CREATE LASTCHILD`, must run first to bring the tree element into existence. Declaring an OutputRoot reference before its path exists will fail.

   ```sql
   -- InputRoot ref and simple vars: at the top
   DECLARE inRef    REFERENCE TO InputRoot.XMLNSC.Order;
   DECLARE counter  INTEGER 0;

   -- First SET creates the output path
   SET OutputRoot.XMLNSC.Result.Header.Id = inRef.Id;

   -- OutputRoot ref: after the tree is created
   DECLARE outRef REFERENCE TO OutputRoot.XMLNSC.Result;
   SET outRef.Body.Field = inRef.Body;
   ```

   For loop-nested references, declare outside the loop and use `MOVE` to reposition inside:

   ```sql
   DECLARE itemIdx INTEGER 0;
   DECLARE varRef  REFERENCE TO src;  -- placeholder, repositioned inside loop

   DECLARE itemRef REFERENCE TO src.ns:Items.ns:Item[1];
   WHILE LASTMOVE(itemRef) DO
       SET itemIdx = itemIdx + 1;
       MOVE varRef TO itemRef.ns:Variants.ns:Variant[1];
       WHILE LASTMOVE(varRef) DO
           ...
           MOVE varRef NEXTSIBLING REPEAT NAME;
       END WHILE;
       MOVE itemRef NEXTSIBLING REPEAT NAME;
   END WHILE;
   ```

   #### EXTERNAL variable scope

   `DECLARE x EXTERNAL` variables declared at file scope are shared across **all ESQL files in the same ACE application**. A single declaration in one `.esql` file is sufficient — do not redeclare in every file that uses the variable.

   ```sql
   -- Declared once in any .esql file in the application:
   DECLARE systemEnv EXTERNAL CHARACTER 'DEV';
   ```

   - Use `EXTERNAL` for deploy-time configuration — it is read-only at runtime.
   - Declare it at module or schema scope only, never inside a FUNCTION/PROCEDURE.
   - Each `EXTERNAL` maps to a flow user-defined property (UDP). Precedence: BAR override → value set on the flow (`eStructuralFeatures` in the `.msgflow`) → the `DECLARE` default.
   - A UDP is flow-wide, subflows included: a subflow embedded twice gets the **same** value both times — you cannot give the two copies different values.

   #### SHARED variables — per-flow in-memory cache

   `DECLARE x SHARED <type>` keeps its value across messages and across all additional instances (threads) of the flow. Typical use: a lookup cache loaded once from a DB on the first message.
   - Declare at **module or schema scope only**, never inside a FUNCTION/PROCEDURE.
   - Every thread sees it — wrap the check-and-load (or any update) in `BEGIN ATOMIC ... END;`, otherwise two threads can both load it.
   - Not persisted, not transactional: lost on restart/redeploy, and a rollback does not undo changes to it.
   - Flow-scoped — not visible to other flows or servers. For anything wider use the embedded global cache.
   - Never refreshes itself. If the source data changes you need a reload strategy (timestamp/TTL check, or redeploy).
   - For a value that only lives within one message, use a plain `DECLARE` — not `SHARED`.

   ```sql
   DECLARE rates SHARED ROW;
   ...
   BEGIN ATOMIC
     IF rates.loaded IS NULL THEN
       SET rates.r[] = SELECT ... FROM Database.FXRATES AS F;
       SET rates.loaded = TRUE;
     END IF;
   END;
   ```

   #### PROPAGATE + RETURN — avoid sending the message twice

   `RETURN TRUE` at the end of `Main` propagates to `out` again. If you have already used `PROPAGATE` (to a terminal or a label), end that path with `RETURN FALSE` so the message is not sent twice. With branches, check every one: the common mistake is `PROPAGATE` in one branch while the template's `RETURN TRUE;` is still at the bottom.

   #### Datetime format — always use `HH` (24-hour), never `hh` (12-hour)

   When building datetime strings with `CAST(... AS CHARACTER FORMAT '...')`, always use `HH` for hours. `hh` is 12-hour clock and produces silently wrong values for any time after noon.

   ```sql
   -- Correct: ISO 8601 via built-in format token
   SET outRef.CreationDateTime = CAST(CURRENT_TIMESTAMP AS CHARACTER FORMAT 'IU');

   -- Correct: manual ISO 8601 — note HH not hh
   SET outRef.Timestamp = CAST(CURRENT_TIMESTAMP AS CHARACTER FORMAT 'yyyy-MM-dd''T''HH:mm:ss''Z''');

   -- WRONG — hh is 12-hour; 13:05 becomes 01:05
   SET outRef.Timestamp = CAST(CURRENT_TIMESTAMP AS CHARACTER FORMAT 'yyyy-MM-dd''T''hh:mm:ss''Z''');
   ```

# Task Completion Checklist

To **compare two or more `.msgflow` files**, read **`FlowCompare.md`** first.

Before responding, run through **`ReviewChecklist.md`** — it covers project scaffold, flow nodes, Compute/WSRequest/File/MQ/connector node rules, ESQL correctness (cross-domain assignment, JSON arrays, FIELDVALUE, RANDOM vs RAND, reserved words, datetime format, DECLARE placement), simplicity, and the final response requirements.

