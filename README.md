# Catchr TypeScript SDK

Private preview of the Catchr public API. Build from this checkout with `npm ci && npm run build`.

## Discover connectors, inspect inventory and check organization usage

Supply `CATCHR_API_KEY` through your environment or secret manager. Keep the key
out of source control and browser code. Use a server with Catchr public API v1
enabled. Run each example separately. The lookup for an unknown action
demonstrates HTTP 404.

### GET /v1/accounts – List accounts across sources grouped by platform and account ID

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.listAccounts({"scope": "available", "platform": "facebook-ads"});
console.log(result);
~~~

### GET /v1/accounts/{platform}/{id} – Get one account and its source activations

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.getAccount({"platform": "facebook-ads", "id": "act_111"});
console.log(result);
~~~

### GET /v1/connectors – List available connectors

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.listConnectors({"category": "ads", "capability": "source"});
console.log(result);
~~~

### GET /v1/connectors/{platform} – Describe the capabilities and options of a connector

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.getConnector({"platform": "facebook-ads"});
console.log(result);
~~~

### GET /v1/connectors/{platform}/actions – List supported actions

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.listConnectorActions({"platform": "facebook-ads"});
console.log(result);
~~~

### GET /v1/connectors/{platform}/actions/{id} – Describe an available action

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.getConnectorAction({"platform": "facebook-ads", "id": "unknown"});
console.log(result);
~~~

### GET /v1/connectors/{platform}/destination – Describe destination job options

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.getConnectorDestination({"platform": "big-query"});
console.log(result);
~~~

### GET /v1/connectors/{platform}/source/fields – Search fields for a connector, report or connected account

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.listConnectorFields({"platform": "amazon-ads", "kind": "metric", "limit": 2, "options": {"report": "SPONSORED_PRODUCTS"}});
console.log(result);
~~~

### GET /v1/connectors/{platform}/source/fields/{id} – Describe one field for the selected context

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.getConnectorField({"platform": "shopify", "id": "customer/city"});
console.log(result);
~~~

### GET /v1/destinations – List configured export destinations

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.listDestinations({"platform": "big-query"});
console.log(result);
~~~

### GET /v1/destinations/{id} – Inspect a destination and its public settings

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.getDestination({"id": "1"});
console.log(result);
~~~

### GET /v1/me – Identify the organization associated with the API key

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.me();
console.log(result);
~~~

### GET /v1/usage – Get organization usage and limits for the last 30 days

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.usage();
console.log(result);
~~~

### POST /v1/query – Query one or more accounts as JSON or CSV

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.query({"platform": "facebook-ads", "accounts": [{"id": "act_111", "sourceId": "1"}], "date": "LAST_7_DAYS", "fields": ["campaign_name", "clicks"], "filters": [{"field": "clicks", "type": "greater_than", "value": 0}], "format": "json"});
console.log(result);
~~~

### GET /v1/sources – List configured sources and account counts

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.listSources({"include": "accounts"});
console.log(result);
~~~

### GET /v1/sources/{id} – Inspect a configured source

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.getSource({"id": "1", "include": "accounts"});
console.log(result);
~~~

### GET /v1/sources/{id}/accounts – List accounts with activation relative to one source

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.listSourceAccounts({"id": "1", "scope": "inactive"});
console.log(result);
~~~

The identity response contains an organization with a string ID and a name.

~~~json
{"organization":{"id":"12345","name":"Acme Agency"}}
~~~

The usage response covers the rolling last 30 days. Each summary contains `used`
and `limit` for platforms and accounts. A null limit means unlimited capacity.
Identify an account by its platform and ID. See `usage.json` for a complete example.

If you receive HTTP 401, check that the key is current. Replace it if someone
regenerated the company key. If the organization is unexpected, check which
company supplied your key before making further requests.

## Verify the checkout

Run `python3 verify.py` to build and exercise the client against a local test server.
No real credentials are required.

Generated from Catchr public OpenAPI 1.0.0 by Atome.
Submit changes to the generation templates there. The bundled contract SHA-256 is
`0a8e0bb0e5edfaacc60b8b041e420fdc4ed4e544794ce0d5e5e7e0a3640b959d`.
