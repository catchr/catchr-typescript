# Changelog

See GitHub Releases for published versions.

## 1.1.0

- Discover the actions, input schemas and connector options available for an advertising platform.
- List campaigns and preview, confirm or inspect a change across one or more accounts.
- Create paused campaigns and ads on supported connectors and check provider IDs per target.

## 1.0.0

- Move POST /v1/query to POST /v1/analytics/query. The old route has been removed.
- Use catchr analytics query in place of catchr query.
- Add Analytics custom field operations. These return HTTP 501 until implementation is available.

## 0.1.0

- Check workspace identity and usage limits.
- Discover connector fields and list sources, accounts and destinations.
- Query campaign performance as JSON or CSV.
- Run a campaign example against a local test server with `python3 verify.py`.
