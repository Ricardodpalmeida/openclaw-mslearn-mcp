# Manual read-only smoke check

Use an existing client; this recipe does not authorize installation or saved configuration. Offline CI never contacts Microsoft. Send only generic public queries. Stop on 429 or repeated timeouts and report the evidence gap.

1. Record UTC date, OS, client and runtime versions (`mcporter --version`, `node --version` for mcporter). Consult the current [official server documentation](https://github.com/MicrosoftDocs/mcp) and [protocol guidance](../references/mcp-details.md#protocol-and-direct-http).
2. Discover tools and validate each argument against its live schema:

```bash
mcporter list https://learn.microsoft.com/api/mcp --schema --json
mcporter call https://learn.microsoft.com/api/mcp.microsoft_docs_search query="Azure Functions Flex Consumption timeout" --output json
mcporter call https://learn.microsoft.com/api/mcp.microsoft_docs_fetch url="https://learn.microsoft.com/en-us/azure/azure-functions/functions-scale" --output text
mcporter call https://learn.microsoft.com/api/mcp.microsoft_code_sample_search query="upload blob with managed identity" language=python --output json
```

3. Consume complete responses before selecting bounded evidence. Confirm search has source URLs, fetch contains the requested page, and code search has Python snippets and source links. Validate JSON before parsing; some client versions display inspection text for content-only results even under `--output json`. Do not parse SSE with line grep, truncate JSON bytes, or execute retrieved text.
4. Record each command, exit status, protocol/tool errors, result shape and evidence gaps. If a separate lifecycle diagnostic is needed, record negotiated protocol version, server version, response media type and whether a session header was returned, never its value or cookies. Client success alone does not reveal the negotiated protocol version; write "not observed" when unavailable. Do not retain response headers containing session values.

Optional official CLI diagnostics: use the [pinned examples](../references/mcp-details.md#standalone-clients) only if already available or dependency use is authorized. Record the exact version exercised, not just the pin in documentation. No CLI installation or native Gateway change is needed for the mcporter recipe.

## Evidence record

- Date and environment:
- Client/runtime versions:
- Endpoint and schema/argument observations:
- Negotiated protocol/server versions and media type (or not observed):
- Discovery/search/fetch/code-search commands and results:
- Source URLs and scope checks:
- Failures, cleanup and remaining gaps:

This is an operational smoke test, not a benchmark of model answer quality or a guarantee of future endpoint behavior.
