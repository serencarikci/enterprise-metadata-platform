
from __future__ import annotations

import uuid

from fastapi import APIRouter, Query

from app.api.dependencies.auth import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.lineage.graph import (
    build_graph,
    downstream,
    find_node_by_asset,
    impact_analysis,
    shortest_path,
    upstream,
)
from app.models import LineageEdge, LineageNode
from app.schemas import ManualLineageCreate

router = APIRouter(prefix="/lineage", tags=["Lineage"])

def _load_graph(db, scan_id: uuid.UUID | None = None):
    nq = db.query(LineageNode)
    eq = db.query(LineageEdge)
    if scan_id:
        nq = nq.filter(LineageNode.metadata_scan_id == scan_id)
        eq = eq.filter(LineageEdge.metadata_scan_id == scan_id)
    nodes = [
        {
            "id": n.id,
            "asset_type": n.asset_type,
            "asset_reference_id": n.asset_reference_id,
            "display_name": n.display_name,
        }
        for n in nq.all()
    ]
    edges = [
        {
            "id": e.id,
            "source_node_id": e.source_node_id,
            "target_node_id": e.target_node_id,
            "lineage_type": e.lineage_type,
            "confidence_score": e.confidence_score,
            "transformation_expression": e.transformation_expression,
        }
        for e in eq.all()
    ]
    return build_graph(nodes, edges)

@router.get("/assets/{asset_type}/{asset_id}")
def get_asset_graph(
    asset_type: str,
    asset_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    scan_id: uuid.UUID | None = None,
) -> dict:
    g = _load_graph(db, scan_id)
    node_id = find_node_by_asset(g, asset_type.upper(), asset_id)
    if not node_id:
        raise NotFoundError("Lineage node not found")
    up = upstream(g, node_id, depth=2)
    down = downstream(g, node_id, depth=2)
    node_ids = {n["id"] for n in up["nodes"]} | {n["id"] for n in down["nodes"]}
    nodes = [n for n in (up["nodes"] + down["nodes"]) if n["id"] in node_ids]

    seen = set()
    unique_nodes = []
    for n in nodes:
        if n["id"] not in seen:
            seen.add(n["id"])
            unique_nodes.append(n)
    edges = []
    seen_e = set()
    for e in up["edges"] + down["edges"]:
        key = (e["source"], e["target"])
        if key not in seen_e:
            seen_e.add(key)
            edges.append(e)
    return {"center": node_id, "nodes": unique_nodes, "edges": edges}

@router.get("/assets/{asset_type}/{asset_id}/upstream")
def get_upstream(
    asset_type: str,
    asset_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    depth: int | None = Query(default=None),
) -> dict:
    g = _load_graph(db)
    node_id = find_node_by_asset(g, asset_type.upper(), asset_id)
    if not node_id:
        raise NotFoundError("Lineage node not found")
    return upstream(g, node_id, depth=depth)

@router.get("/assets/{asset_type}/{asset_id}/downstream")
def get_downstream(
    asset_type: str,
    asset_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    depth: int | None = Query(default=None),
) -> dict:
    g = _load_graph(db)
    node_id = find_node_by_asset(g, asset_type.upper(), asset_id)
    if not node_id:
        raise NotFoundError("Lineage node not found")
    return downstream(g, node_id, depth=depth)

@router.get("/assets/{asset_type}/{asset_id}/impact")
def get_impact(asset_type: str, asset_id: uuid.UUID, db: DbSession, user: CurrentUser) -> dict:
    g = _load_graph(db)
    node_id = find_node_by_asset(g, asset_type.upper(), asset_id)
    if not node_id:
        raise NotFoundError("Lineage node not found")
    return impact_analysis(g, node_id)

@router.get("/path")
def get_path(
    source_type: str,
    source_id: uuid.UUID,
    target_type: str,
    target_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
) -> dict:
    g = _load_graph(db)
    s = find_node_by_asset(g, source_type.upper(), source_id)
    t = find_node_by_asset(g, target_type.upper(), target_id)
    if not s or not t:
        raise NotFoundError("Lineage node not found")
    return {"path": shortest_path(g, s, t)}

@router.post("/manual", status_code=201)
def create_manual(payload: ManualLineageCreate, db: DbSession, user: CurrentUser) -> dict:
    src = (
        db.query(LineageNode)
        .filter(
            LineageNode.metadata_scan_id == payload.metadata_scan_id,
            LineageNode.asset_type == payload.source_asset_type,
            LineageNode.asset_reference_id == payload.source_asset_id,
        )
        .first()
    )
    tgt = (
        db.query(LineageNode)
        .filter(
            LineageNode.metadata_scan_id == payload.metadata_scan_id,
            LineageNode.asset_type == payload.target_asset_type,
            LineageNode.asset_reference_id == payload.target_asset_id,
        )
        .first()
    )
    if not src:
        src = LineageNode(
            metadata_scan_id=payload.metadata_scan_id,
            asset_type=payload.source_asset_type,
            asset_reference_id=payload.source_asset_id,
            display_name=f"{payload.source_asset_type}:{payload.source_asset_id}",
        )
        db.add(src)
        db.flush()
    if not tgt:
        tgt = LineageNode(
            metadata_scan_id=payload.metadata_scan_id,
            asset_type=payload.target_asset_type,
            asset_reference_id=payload.target_asset_id,
            display_name=f"{payload.target_asset_type}:{payload.target_asset_id}",
        )
        db.add(tgt)
        db.flush()
    edge = LineageEdge(
        metadata_scan_id=payload.metadata_scan_id,
        source_node_id=src.id,
        target_node_id=tgt.id,
        lineage_type=payload.lineage_type,
        transformation_expression=payload.transformation_expression,
        confidence_score=payload.confidence_score,
    )
    db.add(edge)
    db.commit()
    return {"id": str(edge.id), "source_node_id": str(src.id), "target_node_id": str(tgt.id)}
