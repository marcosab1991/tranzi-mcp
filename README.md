# Tranzi MCP

Free, public [MCP](https://modelcontextprotocol.io) server with **real-time public
transport** for Valencia (EMT buses, Metrovalencia metro/tram, MetroBus), Alicante
(TRAM) and Barcelona (TMB bus and metro).

**Hosted endpoint:** `https://tranzi.of-ab.eu/mcp`
Streamable HTTP · no authentication · 60 requests/minute per IP

## Tools

- `search_stops` — search stops and stations by name in Valencia, Alicante and Barcelona
- `get_arrivals` — live next arrivals at a stop
- `nearby_stops` — stops near coordinates, with distances
- `plan_journey` — public-transport route between two points in Valencia

## Connect

Claude Code:

```bash
claude mcp add --transport http tranzi https://tranzi.of-ab.eu/mcp
```

Cursor / VS Code MCP config:

```json
"tranzi": { "url": "https://tranzi.of-ab.eu/mcp" }
```

Muse and other remote MCP clients: add a server with URL
`https://tranzi.of-ab.eu/mcp`.

Then ask things like "When is the next metro at Xàtiva?" or "How do I get from
Campanar to the City of Arts by public transport?"

## About

Tranzi is an independent, unofficial project by the Tranzi team, built on operator
open data. Data sources: https://tranzi.of-ab.eu/sobre-los-datos
Developers page: https://tranzi.of-ab.eu/developers
Commercial use or higher limits: tranzi@of-ab.eu

## License

Copyright (C) 2026 Team Tranzi

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU Affero General Public License as published by the Free
Software Foundation, version 3 of the License. See [LICENSE](LICENSE) for the
full text. SPDX-License-Identifier: AGPL-3.0-only

## Glama

Tranzi is listed on [Glama](https://glama.ai/mcp/servers/marcosab1991/tranzi-mcp):
browse its tools and quality score there, or test the server online with the
[MCP Inspector](https://glama.ai/mcp/inspector).
