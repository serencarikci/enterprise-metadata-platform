
from __future__ import annotations

from typing import Any
from uuid import UUID

import networkx as nx


def build_graph(
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> nx.DiGraph:
    g = nx.DiGraph()
    for n in nodes:
        g.add_node(
            str(n["id"]),
            asset_type=n["asset_type"],
            asset_reference_id=str(n["asset_reference_id"]),
            display_name=n["display_name"],
        )
    for e in edges:
        g.add_edge(
            str(e["source_node_id"]),
            str(e["target_node_id"]),
            lineage_type=e.get("lineage_type"),
            confidence_score=e.get("confidence_score", 1.0),
            transformation_expression=e.get("transformation_expression"),
            id=str(e["id"]),
        )
    return g

def find_node_by_asset(g: nx.DiGraph, asset_type: str, asset_id: UUID | str) -> str | None:
    target = str(asset_id)
    for node_id, data in g.nodes(data=True):
        if data.get("asset_type") == asset_type and data.get("asset_reference_id") == target:
            return node_id
    return None

def upstream(g: nx.DiGraph, node_id: str, depth: int | None = None) -> dict[str, Any]:
    if node_id not in g:
        return {"nodes": [], "edges": []}
    ancestors = nx.ancestors(g, node_id)
    if depth is not None:
        lengths = nx.single_source_shortest_path_length(g.reverse(), node_id, cutoff=depth)
        ancestors = {n for n in ancestors if n in lengths}
    sub = g.subgraph(ancestors | {node_id}).copy()
    return _serialize(sub)

def downstream(g: nx.DiGraph, node_id: str, depth: int | None = None) -> dict[str, Any]:
    if node_id not in g:
        return {"nodes": [], "edges": []}
    descendants = nx.descendants(g, node_id)
    if depth is not None:
        lengths = nx.single_source_shortest_path_length(g, node_id, cutoff=depth)
        descendants = {n for n in descendants if n in lengths}
    sub = g.subgraph(descendants | {node_id}).copy()
    return _serialize(sub)

def impact_analysis(g: nx.DiGraph, node_id: str) -> dict[str, Any]:
    result = downstream(g, node_id)
    result["impacted_count"] = max(0, len(result["nodes"]) - 1)
    return result

def shortest_path(g: nx.DiGraph, source_id: str, target_id: str) -> list[str]:
    try:
        return nx.shortest_path(g, source_id, target_id)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return []

def _serialize(g: nx.DiGraph) -> dict[str, Any]:
    nodes = [{"id": n, **data} for n, data in g.nodes(data=True)]
    edges = [{"source": u, "target": v, **data} for u, v, data in g.edges(data=True)]
    return {"nodes": nodes, "edges": edges}
