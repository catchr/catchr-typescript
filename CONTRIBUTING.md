# Contributing

Open an issue for a bug or feature request. Include a small example with
invented accounts, fields and results. For vulnerabilities, follow the
[private reporting instructions](SECURITY.md).

Catchr generates these files centrally from the API contract and templates.
The maintainers apply fixes upstream and regenerate the affected clients.
Discuss a change in an issue before sending a patch here. Direct edits to
managed files can be replaced during the next sync.

Run `python3 verify.py` from the checkout root to install dependencies,
build the client and exercise a local HTTP server with synthetic credentials.
The test covers successful queries, rejected keys and JSON and CSV results.
