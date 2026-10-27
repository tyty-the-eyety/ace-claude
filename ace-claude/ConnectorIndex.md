# Connector Index

Three tiers — always read the highest tier available for your connector before authoring.

---

## Tier 1 — Runtime-proven

Verified against real infrastructure (deployed, driven with live messages, output observed). Start here.

| Connector | Guide | Examples |
|---|---|---|
| Amazon S3 | `AmazonS3.md` | `examples/s3/` |
| Kafka | — | `examples/kafka/` |
| LDAP | — | `examples/ldap/` |
| MQTT (Mosquitto) | — | `examples/mqtt/` |
| Slack | `Slack.md` | `examples/slack/` |

> Kafka, LDAP and MQTT have demo-apps and copy-ready examples but no top-level `.md` file — read the example `README.md` directly.

---

## Tier 2 — Documented (not runtime-proven here)

Substantial per-connector guides written from the product's connector contracts. Not verified against live infrastructure in this environment.

| Connector | Guide |
|---|---|
| Box | `Box.md` |
| Dropbox | `Dropbox.md` |
| GitHub | `GitHub.md` |
| GitLab | `GitLab.md` |
| Google Cloud Storage | `GoogleCloudStorage.md` |
| IBM Cloudant | `IBMCloudant.md` |
| Jenkins | `Jenkins.md` |
| Jira | `Jira.md` |
| Microsoft Azure Blob Storage | `MicrosoftAzureBlobstorage.md` |
| Microsoft Excel Online | `MicrosoftExcelOnline.md` |
| Microsoft SharePoint | `MicrosoftSharePoint.md` |
| Redis | `Redis.md` |
| Salesforce | `Salesforce.md` |
| ServiceNow | `ServiceNow.md` |

---

## Tier 3 — Reference only (`connectors/` directory)

92 connectors. Lightweight reference derived from product connector contracts — not runtime-proven and not individually reviewed. Use as a starting point; verify node type names and policy structure from a runtime-proven example before deploying.

A few notable entries:

| Connector | File |
|---|---|
| Amazon DynamoDB | `connectors/amazondynamodb.md` |
| Amazon SQS | `connectors/amazonsqs.md` |
| Azure Service Bus | `connectors/azureservicebus.md` |
| Confluence | `connectors/confluence.md` |
| DocuSign | `connectors/docusign.md` |
| Gmail | `connectors/gmail.md` |
| Google BigQuery | `connectors/googlebigquery.md` |
| Google Drive | `connectors/googledrive.md` |
| HubSpot | `connectors/hubspotmarketing.md` |
| Microsoft Teams | `connectors/msteams.md` |
| Salesforce Marketing Cloud | `connectors/salesforcemc.md` |
| SAP SuccessFactors | `connectors/sapsuccessfactors.md` |
| ServiceNow (LDAP) | `connectors/ldap.md` |
| Shopify | `connectors/shopify.md` |
| Snowflake | `connectors/snowflake.md` |
| Twilio | `connectors/twilio.md` |
| Workday | `connectors/workday.md` |
| Zendesk | `connectors/zendeskservice.md` |

For the full list: `ls ace-claude/connectors/`

---

## General connector rules

Regardless of tier, these rules apply to every ApplicationConnector flow:

- Read `SKILL.md` § "Connector Request node general rules" before authoring any connector node
- Every connector Request node needs: `schemaPrefix`, `policyUrl`, and empty `gen/` schema files
- Connector Input nodes need a **separate** `*event` policy section — different from the Request node policy
- Wire `OutTerminal.noData` on any retrieve/list action — it fires when the query returns no results
- Filter-driven actions (list, delete) need a `<filter>` **child element** — not the `filter=""` attribute
- Read the connector's own model file in `server/nodejs_all/.../loopback-connector-<name>/` for the definitive list of operations, object names, and property names
