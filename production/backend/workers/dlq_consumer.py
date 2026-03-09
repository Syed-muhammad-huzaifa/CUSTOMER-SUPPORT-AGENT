"""
DLQ (Dead-Letter Queue) consumer worker.

Consumes from fte.dlq:
  1. Log each failed event with full context
  2. Alert on repeated failures (same original_message_id > MAX_RETRIES)
  3. Publish failure metric to fte.metrics

Messages land in fte.dlq when message_processor fails all retries.
This worker provides visibility and alerting — no automatic re-processing
(manual re-injection should be done by ops after root-cause analysis).
"""

from __future__ import annotations

import asyncio
import json
import os
import signal
import structlog

from kafka.consumer import BaseConsumer
from kafka.producer import publish
from kafka.topics import TOPIC_DLQ, TOPIC_METRICS
from kafka.schemas import MetricEvent

logger = structlog.get_logger(__name__)

# After this many DLQ entries for the same original_message_id, emit a high-severity alert
MAX_RETRIES_BEFORE_ALERT = 3

# In-memory counter: original_message_id → count  (resets on restart — acceptable)
_failure_counts: dict[str, int] = {}


class DLQConsumer(BaseConsumer):
    """Processes dead-letter queue events for visibility and alerting."""

    def __init__(self):
        super().__init__(
            topics=[TOPIC_DLQ],
            group_id=os.environ.get("KAFKA_DLQ_CONSUMER_GROUP", "dlq-workers"),
        )

    async def process_message(self, payload: dict, key, topic: str) -> None:
        dlq_id = payload.get("dlq_id", "unknown")
        original_id = payload.get("original_message_id", "unknown")
        channel = payload.get("channel", "unknown")
        error_type = payload.get("error_type", "")
        error_message = payload.get("error_message", "")
        retry_count = payload.get("retry_count", 0)

        # Track failure frequency per original message
        _failure_counts[original_id] = _failure_counts.get(original_id, 0) + 1
        total_failures = _failure_counts[original_id]

        severity = "critical" if total_failures >= MAX_RETRIES_BEFORE_ALERT else "warning"

        logger.log(
            "error" if severity == "critical" else "warning",
            "dlq_event_received",
            dlq_id=dlq_id,
            original_message_id=original_id,
            channel=channel,
            error_type=error_type,
            error_message=error_message[:200],
            retry_count=retry_count,
            total_failures=total_failures,
            severity=severity,
        )

        if severity == "critical":
            logger.error(
                "dlq_repeated_failure_alert",
                original_message_id=original_id,
                total_failures=total_failures,
                channel=channel,
                error_type=error_type,
                action_required="Manual investigation required — message cannot be auto-processed",
            )

        # Publish DLQ metric so Grafana/monitoring can track failure rates
        try:
            metric = MetricEvent(
                metric_type="escalation",  # reuse escalation slot for DLQ tracking
                value=1.0,
                channel=channel,
                labels={"event": "dlq", "error_type": error_type, "severity": severity},
            )
            await publish(TOPIC_METRICS, metric)
        except Exception as exc:
            logger.warning("dlq_metric_publish_failed", error=str(exc))


async def main():
    """Entry point for the DLQ consumer worker."""
    consumer = DLQConsumer()

    from database.connection import init_pool
    await init_pool()

    from kafka.producer import init_producer
    await init_producer()

    loop = asyncio.get_running_loop()
    stop = asyncio.Event()

    def handle_shutdown():
        logger.info("dlq_worker_shutdown_signal_received")
        stop.set()

    loop.add_signal_handler(signal.SIGTERM, handle_shutdown)
    loop.add_signal_handler(signal.SIGINT, handle_shutdown)

    logger.info("dlq_consumer_starting",
                topic=TOPIC_DLQ,
                group=os.environ.get("KAFKA_DLQ_CONSUMER_GROUP", "dlq-workers"))

    task = asyncio.create_task(consumer.run())
    await stop.wait()

    logger.info("dlq_consumer_stopping")
    await consumer.stop()
    task.cancel()


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    asyncio.run(main())
