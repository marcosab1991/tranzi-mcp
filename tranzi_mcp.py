#!/usr/bin/env python3
"""Tranzi MCP server (streamable HTTP, stateless JSON-RPC).

Copyright (C) 2026 Team Tranzi
Licensed under the GNU Affero General Public License v3.0 (see LICENSE).

Public read-only tools over the local Tranzi API (127.0.0.1:8877):
search_stops, get_arrivals, nearby_stops, plan_journey.
No auth; nginx rate-limits /mcp. ETA responses reuse Tranzi's 30 s cache.
"""
import json
import math
import urllib.parse
import urllib.request

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

import os
API = os.environ.get("TRANZI_API", "http://127.0.0.1:8877")
app = FastAPI(title="Tranzi MCP", docs_url=None, redoc_url=None, openapi_url=None)

TOOLS = [
    {
        "name": "search_stops",
        "description": "Search public transport stops by name in Valencia (EMT bus, Metrovalencia, MetroBus), Alicante TRAM and Barcelona TMB. Returns stop id, type, name, coordinates and lines. Use the id+type with get_arrivals.",
        "inputSchema": {"type": "object", "properties": {
            "query": {"type": "string", "description": "Stop name, e.g. 'Xàtiva' or 'Estació del Nord'"}},
            "required": ["query"]},
    },
    {
        "name": "get_arrivals",
        "description": "Live next arrivals at a stop: line, destination and minutes. Get stop_id and stop_type from search_stops or nearby_stops first.",
        "inputSchema": {"type": "object", "properties": {
            "stop_id": {"type": "string"},
            "stop_type": {"type": "string", "description": "metro, bus, metrobus, tram or tmb"}},
            "required": ["stop_id", "stop_type"]},
    },
    {
        "name": "nearby_stops",
        "description": "Stops near a latitude/longitude, sorted by distance.",
        "inputSchema": {"type": "object", "properties": {
            "lat": {"type": "number"}, "lng": {"type": "number"},
            "radius_m": {"type": "number", "default": 500}},
            "required": ["lat", "lng"]},
    },
    {
        "name": "plan_journey",
        "description": "Plan a public-transport journey in Valencia between two coordinates. Returns routes with duration, walking distance, transfers and legs.",
        "inputSchema": {"type": "object", "properties": {
            "origin_lat": {"type": "number"}, "origin_lng": {"type": "number"},
            "dest_lat": {"type": "number"}, "dest_lng": {"type": "number"}},
            "required": ["origin_lat", "origin_lng", "dest_lat", "dest_lng"]},
    },
]


def api_get(path, params):
    url = API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "tranzi-mcp/1.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.load(resp)


def call_tool(name, args):
    if name == "search_stops":
        data = api_get("/api/search", {"q": args["query"]})
        return {"stops": data.get("data", [])[:15]}
    if name == "get_arrivals":
        data = api_get("/api/eta", {"id": args["stop_id"], "type": args["stop_type"]})
        return {"cached": data.get("cached"), "arrivals": data.get("data", [])}
    if name == "nearby_stops":
        lat, lng = float(args["lat"]), float(args["lng"])
        radius = float(args.get("radius_m", 500))
        dlat = radius / 111_320
        dlng = radius / (111_320 * max(math.cos(math.radians(lat)), 0.2))
        data = api_get("/api/stops", {"min_lat": lat - dlat, "max_lat": lat + dlat,
                                      "min_lng": lng - dlng, "max_lng": lng + dlng})
        stops = data.get("data", data if isinstance(data, list) else [])
        out = []
        for s in stops:
            loc = s.get("location") or {}
            if "lat" not in loc:
                continue
            dist = math.hypot((loc["lat"] - lat) * 111_320,
                              (loc["lng"] - lng) * 111_320 * math.cos(math.radians(lat)))
            if dist <= radius:
                out.append({**s, "distance_m": round(dist)})
        out.sort(key=lambda s: s["distance_m"])
        return {"stops": out[:20]}
    if name == "plan_journey":
        data = api_get("/api/journey", {
            "orig_lat": args["origin_lat"], "orig_lng": args["origin_lng"],
            "dest_lat": args["dest_lat"], "dest_lng": args["dest_lng"]})
        routes = []
        for r in data.get("routes", [])[:3]:
            legs = [{k: leg.get(k) for k in
                     ("mode", "routeShortName", "headsign", "start_name",
                      "end_name", "duration_minutes", "distance")}
                    for leg in r.get("legs", [])]
            routes.append({"duration_minutes": r.get("duration_minutes"),
                           "walk_distance_meters": r.get("walk_distance_meters"),
                           "transfers": r.get("transfers"), "legs": legs})
        return {"routes": routes}
    raise ValueError(f"unknown tool: {name}")


@app.get("/mcp")
async def mcp_get():
    return JSONResponse({"name": "Tranzi MCP", "version": "1.0.0",
                         "transport": "streamable-http",
                         "tools": [t["name"] for t in TOOLS],
                         "info": "https://tranzi.of-ab.eu"})


@app.post("/mcp")
async def mcp_post(request: Request):
    try:
        msg = await request.json()
    except Exception:
        return JSONResponse({"jsonrpc": "2.0", "id": None,
                             "error": {"code": -32700, "message": "Parse error"}}, status_code=400)
    method = msg.get("method", "")
    mid = msg.get("id")
    if mid is None:  # notification
        return Response(status_code=202)
    if method == "initialize":
        result = {
            "protocolVersion": (msg.get("params") or {}).get("protocolVersion", "2025-03-26"),
            "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
            "serverInfo": {"name": "tranzi", "version": "1.0.0"},
            "instructions": "Real-time public transport for Valencia (EMT, Metrovalencia, MetroBus), Alicante TRAM and Barcelona TMB, by Tranzi (tranzi.of-ab.eu). Search a stop first, then get its live arrivals; or plan a journey between coordinates.",
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "resources/list":
        result = {"resources": []}
    elif method == "resources/templates/list":
        result = {"resourceTemplates": []}
    elif method == "prompts/list":
        result = {"prompts": []}
    elif method == "tools/call":
        params = msg.get("params") or {}
        try:
            data = call_tool(params.get("name", ""), params.get("arguments") or {})
            result = {"content": [{"type": "text",
                                   "text": json.dumps(data, ensure_ascii=False)}],
                      "isError": False}
        except Exception as exc:  # upstream timeout etc: report, don't crash
            result = {"content": [{"type": "text",
                                   "text": f"Tranzi upstream error: {exc}"}],
                      "isError": True}
    else:
        return JSONResponse({"jsonrpc": "2.0", "id": mid,
                             "error": {"code": -32601, "message": f"Method not found: {method}"}})
    return JSONResponse({"jsonrpc": "2.0", "id": mid, "result": result})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8890")))
