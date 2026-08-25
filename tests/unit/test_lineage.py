"""Tests for lineage tracking."""

from pathlib import Path

import pytest

from packages.lineage.tracker import LineageEdge, LineageNode, LineageTracker, NodeType


class TestLineageTracker:
    """Tests for LineageTracker class."""

    def test_add_node(self, tmp_data_dir: Path) -> None:
        """Test adding a node to lineage graph."""
        tracker = LineageTracker(output_path=tmp_data_dir / "lineage.json")

        node = LineageNode(
            node_id="test_node",
            node_type=NodeType.TABLE,
            name="test_table",
            schema_name="public",
        )

        tracker.add_node(node)
        assert "test_node" in tracker.nodes
        assert tracker.nodes["test_node"].name == "test_table"

    def test_add_edge(self, tmp_data_dir: Path) -> None:
        """Test adding an edge to lineage graph."""
        tracker = LineageTracker(output_path=tmp_data_dir / "lineage.json")

        source = LineageNode(
            node_id="source_node",
            node_type=NodeType.SOURCE,
            name="source",
        )
        target = LineageNode(
            node_id="target_node",
            node_type=NodeType.TABLE,
            name="target",
        )

        tracker.add_node(source)
        tracker.add_node(target)

        edge = LineageEdge(
            source_node_id="source_node",
            target_node_id="target_node",
            transformation="test transformation",
        )

        tracker.add_edge(edge)
        assert len(tracker.edges) == 1
        assert tracker.edges[0].source_node_id == "source_node"

    def test_add_edge_missing_source(self, tmp_data_dir: Path) -> None:
        """Test that adding edge with missing source raises error."""
        tracker = LineageTracker(output_path=tmp_data_dir / "lineage.json")

        target = LineageNode(
            node_id="target_node",
            node_type=NodeType.TABLE,
            name="target",
        )
        tracker.add_node(target)

        edge = LineageEdge(
            source_node_id="missing_source",
            target_node_id="target_node",
        )

        with pytest.raises(ValueError, match="Source node .* not found"):
            tracker.add_edge(edge)

    def test_get_upstream(self, tmp_data_dir: Path) -> None:
        """Test getting upstream dependencies."""
        tracker = LineageTracker(output_path=tmp_data_dir / "lineage.json")

        source = LineageNode(node_id="source", node_type=NodeType.SOURCE, name="source")
        transform = LineageNode(
            node_id="transform", node_type=NodeType.TRANSFORMATION, name="transform"
        )
        target = LineageNode(node_id="target", node_type=NodeType.TABLE, name="target")

        tracker.add_node(source)
        tracker.add_node(transform)
        tracker.add_node(target)

        tracker.add_edge(LineageEdge(source_node_id="source", target_node_id="transform"))
        tracker.add_edge(LineageEdge(source_node_id="transform", target_node_id="target"))

        upstream = tracker.get_upstream("target")
        assert len(upstream) == 1
        assert upstream[0].node_id == "transform"

    def test_get_downstream(self, tmp_data_dir: Path) -> None:
        """Test getting downstream consumers."""
        tracker = LineageTracker(output_path=tmp_data_dir / "lineage.json")

        source = LineageNode(node_id="source", node_type=NodeType.SOURCE, name="source")
        target1 = LineageNode(node_id="target1", node_type=NodeType.TABLE, name="target1")
        target2 = LineageNode(node_id="target2", node_type=NodeType.TABLE, name="target2")

        tracker.add_node(source)
        tracker.add_node(target1)
        tracker.add_node(target2)

        tracker.add_edge(LineageEdge(source_node_id="source", target_node_id="target1"))
        tracker.add_edge(LineageEdge(source_node_id="source", target_node_id="target2"))

        downstream = tracker.get_downstream("source")
        assert len(downstream) == 2
        downstream_ids = {node.node_id for node in downstream}
        assert downstream_ids == {"target1", "target2"}

    def test_export(self, tmp_data_dir: Path) -> None:
        """Test exporting lineage graph to JSON."""
        tracker = LineageTracker(output_path=tmp_data_dir / "lineage.json")

        node = LineageNode(node_id="test", node_type=NodeType.TABLE, name="test")
        tracker.add_node(node)

        tracker.export()
        assert (tmp_data_dir / "lineage.json").exists()
