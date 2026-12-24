# Catchr TypeScript SDK

Private preview of the Catchr public API. Build from this checkout with `npm ci && npm run build`.

## Check your organization and usage

Supply `CATCHR_API_KEY` through your environment or secret manager. Keep the key
out of source control and browser code. Use a server with Catchr public API v1
enabled. Run each example separately.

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
`de31a51784bd18490902f1a325c5b87e3e122f911b8ac4e9d0100c64491fd85b`.
