"""
Metrics collector worker.
Consumes from the metrics Kafka topic and aggregates into agent_metrics table.
Also exposes a /metrics endpoint for Prometheus scraping.
"""

from __future__ import annotations

import asyncio
import os
import signal
from typing import Optional
import structlog

from kafka.consumer import BaseConsumer
from kafka.topics import TOPIC_METRICS
from database import queries as db

logger = structlog.get_logger(__name__)


class MetricsCollector(BaseConsumer):
    """Consumes metric events and stores aggregated metrics in PostgreSQL."""

    def __init__(self):
        super().__init__(
            topics=[TOPIC_METRICS],
            group_id=os.environ.get("KAFKA_METRICS_GROUP", "metrics-collectors"),
        )

    async def process_message(
        self,
        payload: dict,
        key: Optional[bytes],
        topic: str,
    ) -> None:
        """Store metric event in agent_metrics table."""
        metric_type = payload.get("metric_type", "unknown")
        value = float(payload.get("value", 0.0))
        channel = payload.get("channel")
        labels = payload.get("labels", {})

        await db.record_metric(
            metric_name=metric_type,
            metric_value=value,
            channel=channel,
            dimensions=labels,
        )
        logger.debug("metric_recorded", type=metric_type, value=value, channel=channel)


async def main():
    collector = MetricsCollector()

    from database.connection import init_pool
    await init_pool()

    loop = asyncio.get_running_loop()
    stop = asyncio.Event()

    def handle_shutdown():
        logger.info("metrics_collector_shutting_down")
        stop.set()

    loop.add_signal_handler(signal.SIGTERM, handle_shutdown)
    loop.add_signal_handler(signal.SIGINT, handle_shutdown)

    logger.info("metrics_collector_starting")
    task = asyncio.create_task(collector.run())
    await stop.wait()
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    asyncio.run(main())
