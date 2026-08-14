"""Pipeline orchestration."""

import logging
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from packages.lineage.tracker import LineageEdge, LineageNode, LineageTracker, NodeType
from packages.validation.quality import DataQualityCheck, QualityCheckType
from packages.validation.validator import DataValidator
from pipelines.extract.base_extractor import BaseExtractor
from pipelines.load.postgres_loader import PostgresLoader
from pipelines.quality.quality_gate import QualityGate
from pipelines.transform.base_transformer import BaseTransformer

logger = logging.getLogger(__name__)


class Pipeline:
    """Orchestrate ETL/ELT pipeline with quality gates and lineage tracking."""

    def __init__(
        self,
        name: str,
        extractor: BaseExtractor,
        transformer: BaseTransformer,
        loader: PostgresLoader,
        quality_gate: QualityGate,
        lineage_tracker: Optional[LineageTracker] = None,
    ) -> None:
        """
        Initialize pipeline.

        Args:
            name: Pipeline name
            extractor: Data extractor instance
            transformer: Data transformer instance
            loader: Data loader instance
            quality_gate: Quality gate instance
            lineage_tracker: Optional lineage tracker
        """
        self.name = name
        self.extractor = extractor
        self.transformer = transformer
        self.loader = loader
        self.quality_gate = quality_gate
        self.lineage_tracker = lineage_tracker or LineageTracker()

    async def run(
        self,
        table_name: str,
        schema: str = "public",
        track_lineage: bool = True,
    ) -> dict[str, Any]:
        """
        Run the complete pipeline.

        Args:
            table_name: Target table name
            schema: Target schema
            track_lineage: Whether to track data lineage

        Returns:
            Pipeline execution summary
        """
        logger.info(f"Starting pipeline: {self.name}")

        try:
            # Extract
            logger.info("Step 1/4: Extract")
            raw_df = await self.extractor.extract()

            if track_lineage:
                source_node = LineageNode(
                    node_id=f"source_{table_name}",
                    node_type=NodeType.SOURCE,
                    name=f"Source: {table_name}",
                )
                self.lineage_tracker.add_node(source_node)

            # Transform
            logger.info("Step 2/4: Transform")
            transformed_df = await self.transformer.transform(raw_df)

            if track_lineage:
                transform_node = LineageNode(
                    node_id=f"transform_{table_name}",
                    node_type=NodeType.TRANSFORMATION,
                    name=f"Transform: {table_name}",
                )
                self.lineage_tracker.add_node(transform_node)
                self.lineage_tracker.add_edge(
                    LineageEdge(
                        source_node_id=source_node.node_id,
                        target_node_id=transform_node.node_id,
                        transformation="validation and cleaning",
                    )
                )

            # Quality gate
            logger.info("Step 3/4: Quality gate")
            passed, quality_results = self.quality_gate.execute(transformed_df, table_name)

            if not passed:
                raise ValueError(f"Quality gate failed for {table_name}")

            # Load
            logger.info("Step 4/4: Load")
            rows_loaded = self.loader.load(transformed_df, table_name, schema)

            if track_lineage:
                target_node = LineageNode(
                    node_id=f"{schema}_{table_name}",
                    node_type=NodeType.TABLE,
                    name=table_name,
                    schema_name=schema,
                )
                self.lineage_tracker.add_node(target_node)
                self.lineage_tracker.add_edge(
                    LineageEdge(
                        source_node_id=transform_node.node_id,
                        target_node_id=target_node.node_id,
                    )
                )
                self.lineage_tracker.export()

            summary = {
                "pipeline": self.name,
                "table": f"{schema}.{table_name}",
                "status": "SUCCESS",
                "rows_extracted": len(raw_df),
                "rows_transformed": len(transformed_df),
                "rows_loaded": rows_loaded,
                "quality_checks_passed": sum(1 for r in quality_results if r.passed),
                "quality_checks_total": len(quality_results),
            }

            logger.info(f"Pipeline {self.name} completed successfully", extra=summary)
            return summary

        except Exception as e:
            logger.error(f"Pipeline {self.name} failed: {e}")
            return {
                "pipeline": self.name,
                "table": f"{schema}.{table_name}",
                "status": "FAILED",
                "error": str(e),
            }
