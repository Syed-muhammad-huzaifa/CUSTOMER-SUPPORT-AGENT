"""
Async Kafka producer using aiokafka.
Publishes Pydantic events to fte.* topics.
"""

from __future__ import annotations

import os
from typing import Optional
import structlog

from aiokafka import AIOKafkaProducer
from pydantic import BaseModel

logger = structlog.get_logger(__name__)

_producer: Optional[AIOKafkaProducer] = None


async def get_producer() -> AIOKafkaProducer:
    """Return the singleton producer, initializing if needed."""
    global _producer
    if _producer is None:
        await init_producer()
    assert _producer is not None, "Kafka producer failed to initialize"
    return _producer


async def init_producer() -> AIOKafkaProducer:
    """Initialize and start the Kafka producer."""
    global _producer
    bootstrap = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    logger.info("initializing_kafka_producer", bootstrap=bootstrap)

    _producer = AIOKafkaProducer(
        bootstrap_servers=bootstrap,
        # Serialize dict → JSON bytes directly (no double encode)
        value_serializer=lambda v: v if isinstance(v, bytes) else v.encode("utf-8"),
        key_serializer=lambda k: k.encode("utf-8") if k else None,
        acks="all",
        enable_idempotence=True,
    )
    await _producer.start()
    logger.info("kafka_producer_ready")
    return _producer


async def publish(
    topic: str,
    event: BaseModel,
    key: Optional[str] = None,
) -> None:
    """
    Publish a Pydantic model as a JSON event to a Kafka topic.

    Args:
        topic: Kafka topic name (e.g. fte.tickets.incoming)
        event: Pydantic model — serialized directly to JSON bytes
        key: Optional partition key (use customer email/phone for ordering)
    """
    producer = await get_producer()
    # Serialize once: Pydantic model → JSON string → bytes
    payload_bytes = event.model_dump_json().encode("utf-8")
    await producer.send_and_wait(topic, value=payload_bytes, key=key)
    logger.debug("event_published", topic=topic, event_type=type(event).__name__)


async def close_producer() -> None:
    """Gracefully close the Kafka producer."""
    global _producer
    if _producer is not None:
        try:
            await _producer.stop()
        except Exception as exc:
            logger.warning("producer_stop_failed", error=str(exc))
        finally:
            _producer = None
        logger.info("kafka_producer_closed")
