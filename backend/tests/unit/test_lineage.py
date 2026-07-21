from __future__ import annotations

import uuid

from app.lineage.graph import build_graph, downstream, impact_analysis, shortest_path, upstream


def test_lineage_upstream_downstream() -> None:
    a, b, c = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
    nodes = [
        {
            "id": a,
            "asset_type": "TABLE",
            "asset_reference_id": a,
            "display_name": "A",
        },
        {
            "id": b,
            "asset_type": "TABLE",
            "asset_reference_id": b,
            "display_name": "B",
        },
        {
            "id": c,
            "asset_type": "VIEW",
            "asset_reference_id": c,
            "display_name": "C",
        },
    ]
    edges = [
        {
            "id": str(uuid.uuid4()),
            "source_node_id": a,
            "target_node_id": b,
            "lineage_type": "REFERENCES",
        },
        {
            "id": str(uuid.uuid4()),
            "source_node_id": b,
            "target_node_id": c,
            "lineage_type": "DERIVES_FROM",
        },
    ]
    g = build_graph(nodes, edges)
    up = upstream(g, c)
    assert any(n["id"] == a for n in up["nodes"])
    down = downstream(g, a)
    assert any(n["id"] == c for n in down["nodes"])
    impact = impact_analysis(g, a)
    assert impact["impacted_count"] >= 1
    assert shortest_path(g, a, c) == [a, b, c]
