"""Data lineage tracking implementation."""

import json
import logging
from datetime import datetime
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class NodeType(StrEnum):
    """Type of lineage node."""

    SOURCE = "SOURCE"
    TRANSFORMATION = "TRANSFORMATION"
    TABLE = "TABLE"
    VIEW = "VIEW"
    MODEL = "MODEL"
    API = "API"


class LineageNode(BaseModel):
    """A node in the data lineage graph."""

    node_id: str = Field(..., min_length=1)
    node_type: NodeType
    name: str
    schema_name: str | None = None
    description: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class LineageEdge(BaseModel):
    """An edge connecting two nodes in the lineage graph."""

    source_node_id: str
    target_node_id: str
    transformation: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class LineageTracker:
    """Track and visualize data lineage."""

    def __init__(self, output_path: Path | None = None) -> None:
        """
        Initialize the lineage tracker.

        Args:
            output_path: Path to write lineage graph JSON
        """
        self.nodes: dict[str, LineageNode] = {}
        self.edges: list[LineageEdge] = []
        self.output_path = output_path or Path("data/lineage.json")

    def add_node(self, node: LineageNode) -> None:
        """Add a node to the lineage graph."""
        if node.node_id in self.nodes:
            logger.warning(f"Node {node.node_id} already exists, overwriting")
        self.nodes[node.node_id] = node
        logger.info(f"Added lineage node: {node.node_id} ({node.node_type})")

    def add_edge(self, edge: LineageEdge) -> None:
        """Add an edge to the lineage graph."""
        if edge.source_node_id not in self.nodes:
            raise ValueError(f"Source node {edge.source_node_id} not found")
        if edge.target_node_id not in self.nodes:
            raise ValueError(f"Target node {edge.target_node_id} not found")

        self.edges.append(edge)
        logger.info(f"Added lineage edge: {edge.source_node_id} -> {edge.target_node_id}")

    def get_upstream(self, node_id: str) -> list[LineageNode]:
        """Get all upstream dependencies for a node."""
        upstream_ids = {
            edge.source_node_id for edge in self.edges if edge.target_node_id == node_id
        }
        return [self.nodes[nid] for nid in upstream_ids if nid in self.nodes]

    def get_downstream(self, node_id: str) -> list[LineageNode]:
        """Get all downstream consumers of a node."""
        downstream_ids = {
            edge.target_node_id for edge in self.edges if edge.source_node_id == node_id
        }
        return [self.nodes[nid] for nid in downstream_ids if nid in self.nodes]

    def get_full_lineage(self, node_id: str) -> dict[str, list[LineageNode]]:
        """Get full upstream and downstream lineage for a node."""
        return {
            "upstream": self._get_recursive_upstream(node_id),
            "downstream": self._get_recursive_downstream(node_id),
        }

    def _get_recursive_upstream(
        self, node_id: str, visited: set[str] | None = None
    ) -> list[LineageNode]:
        """Recursively get all upstream nodes."""
        if visited is None:
            visited = set()

        if node_id in visited:
            return []

        visited.add(node_id)
        upstream = self.get_upstream(node_id)
        result = list(upstream)

        for node in upstream:
            result.extend(self._get_recursive_upstream(node.node_id, visited))

        return result

    def _get_recursive_downstream(
        self, node_id: str, visited: set[str] | None = None
    ) -> list[LineageNode]:
        """Recursively get all downstream nodes."""
        if visited is None:
            visited = set()

        if node_id in visited:
            return []

        visited.add(node_id)
        downstream = self.get_downstream(node_id)
        result = list(downstream)

        for node in downstream:
            result.extend(self._get_recursive_downstream(node.node_id, visited))

        return result

    def export(self) -> None:
        """Export lineage graph to JSON file."""
        graph = {
            "nodes": [node.model_dump() for node in self.nodes.values()],
            "edges": [edge.model_dump() for edge in self.edges],
            "generated_at": datetime.utcnow().isoformat(),
        }

        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.output_path, "w") as f:
            json.dump(graph, f, indent=2, default=str)

        logger.info(f"Exported lineage graph to {self.output_path}")
