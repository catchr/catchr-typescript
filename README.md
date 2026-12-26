# Catchr TypeScript SDK

[![Client checks](https://github.com/catchr/catchr-typescript/actions/workflows/client.yml/badge.svg?branch=main)](https://github.com/catchr/catchr-typescript/actions/workflows/client.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-7d41f5)](LICENSE)
[![API v1](https://img.shields.io/badge/Catchr_API-v1-1c1642)](https://docs.catchr.io/api/)

Query marketing data from [Catchr](https://www.catchr.io). Discover available
fields, find active accounts and export a campaign report as JSON or CSV.

[API reference](https://docs.catchr.io/api/) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## Install from source

This is a private preview. From the repository root, use Node.js 20+ and npm.

~~~sh
npm ci && npm run build
~~~

The package is `@catchr/sdk`. The campaign example uses the local CommonJS build.

## Verify your workspace

Store the key from **Settings → API** in the `CATCHR_API_KEY` environment
variable on your server. Keep it out of source control and browser code.
Leave `CATCHR_BASE_URL` unset for Catchr. Only override it for a trusted
test server with a separate test key.

~~~typescript
import { Catchr } from "@catchr/sdk";

const client = new Catchr({ apiKey: process.env.CATCHR_API_KEY! });
const result = await client.me();
console.log(result);
~~~

Check the organization name and string ID before requesting any data.

## Get campaign clicks for the last seven days

[Find your active Facebook Ads account and source](https://docs.catchr.io/api/query/).
Replace `act_111` and `1` in [query.json](query.json) with those IDs.
Run the [campaign example](examples/campaigns.cjs) from the repository root.

~~~sh
node examples/campaigns.cjs
~~~

Example output

~~~json
[{"campaign_name":"Paris, France","clicks":12}]
~~~

An empty array means no rows matched. Check the date range and filters.
For HTTP 401, verify the workspace and replace stale keys. For HTTP 404,
check the requested identifier and whether the connector supports the action.

## Operation reference

Run examples separately with your own IDs. The unknown action example
demonstrates HTTP 404. Usage covers the rolling last 30 days. A null
limit means unlimited capacity. See [usage.json](usage.json).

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

## Verify the checkout

Before customizing the sample, run `python3 verify.py` with the prerequisites
above and Python 3.10+ with venv. Rust builds also need rustfmt and clippy.
The local test server uses synthetic credentials and checks the campaign output.

Generated from [Catchr OpenAPI 1.0.0](openapi.json).
Contract SHA-256 `70666aa7499c4f8496fd678da5dc11853b44102decf1cc765fd8abcd124e4efe`.
