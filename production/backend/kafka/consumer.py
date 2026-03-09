"""
Base async Kafka consumer using aiokafka.
Worker classes extend this to implement message processing.
Provides at-least-once delivery via manual offset commit.
"""

from __future__ import annotations

import asyncio
import json
import os
from abc import ABC, abstractmethod
from typing import Optional
import structlog

from aiokafka import AIOKafkaConsumer

logger = structlog.get_logger(__name__)


def _deserialize(data: bytes) -> Optional[dict]:
    """
    Decode raw Kafka bytes to a dict.
    Returns None on bad UTF-8, invalid JSON, or non-object JSON.
    Never raises — errors are returned as None so the caller can commit and skip.
    """
    try:
        decoded = json.loads(data.decode("utf-8"))
        if isinstance(decoded, dict):
            return decoded
        logger.error("message_not_a_dict", actual_type=type(decoded).__name__)
        return None
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        logger.error("message_deserialize_failed", error=str(exc))
        return None


class BaseConsumer(ABC):
    """
    Abstract base class for Kafka consumers.
    Subclasses must override process_message() to handle each event.

    Usage:
        class MyWorker(BaseConsumer):
            def __init__(self):
                super().__init__(topics=["fte.tickets.incoming"])

            async def process_message(self, payload, key, topic):
                # handle the event
                ...
    """

    def __init__(
        self,
        topics: list[str],
        group_id: Optional[str] = None,
    ):
        self.topics = topics
        self.group_id = group_id or os.environ.get("KAFKA_CONSUMER_GROUP", "agent-workers")
        self._consumer: Optional[AIOKafkaConsumer] = None
        self._running = False
        self._started = False  # Tracks whether start() completed successfully

    async def start(self) -> None:
        """Initialize and start the Kafka consumer."""
        bootstrap = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        logger.info(
            "starting_consumer",
            topics=self.topics,
            group_id=self.group_id,
            bootstrap=bootstrap,
        )

        # No value_deserializer — we decode manually per-message so malformed
        # payloads are committed and skipped instead of crashing the whole loop.
        self._consumer = AIOKafkaConsumer(
            *self.topics,
            bootstrap_servers=bootstrap,
            group_id=self.group_id,
            auto_offset_reset="earliest",
            enable_auto_commit=False,  # Manual commit for at-least-once delivery
        )
        await self._consumer.start()
        self._running = True
        self._started = True
        logger.info("consumer_ready", topics=self.topics)

    async def stop(self) -> None:
        """Gracefully stop the consumer and commit pending offsets."""
        self._running = False
        consumer = self._consumer
        self._consumer = None  # Clear before stopping to prevent double-stop

        if consumer is not None and self._started:
            try:
                await consumer.commit()
            except Exception as exc:
                logger.warning("consumer_commit_on_stop_failed", error=str(exc))
            try:
                await consumer.stop()
            except Exception as exc:
                logger.warning("consumer_stop_failed", error=str(exc))

        self._started = False
        logger.info("consumer_stopped", topics=self.topics)

    async def run(self) -> None:
        """
        Main consume loop. Processes messages and commits offsets after each.

        Per-message error handling:
        - None value (tombstone): warning logged, committed, skipped
        - Bad UTF-8 or invalid JSON: error logged, committed, skipped
        - Non-dict JSON (array/string): error logged, committed, skipped
        - process_message raises: error logged, committed — subclass routes to fte.dlq
        - CancelledError: cleanup then re-raised (Python 3.11+ requirement)
        - start() failure: re-raised immediately, stop() NOT called
        """
        try:
            await self.start()
        except Exception as exc:
            logger.error("consumer_start_failed", error=str(exc), exc_info=True)
            raise  # Never started — don't call stop()

        try:
            consumer = self._consumer
            if consumer is None:
                logger.error("consumer_not_initialized")
                return

            async for raw_msg in consumer:
                if not self._running:
                    break

                # Step 1: Guard against tombstone messages (value=None)
                if raw_msg.value is None:
                    logger.warning(
                        "tombstone_message_skipped",
                        topic=raw_msg.topic,
                        offset=raw_msg.offset,
                    )
                    try:
                        await consumer.commit()
                    except Exception:
                        pass
                    continue

                # Step 2: Deserialize bytes → dict.
                # _deserialize returns None on any decode error — never raises.
                payload: Optional[dict] = _deserialize(raw_msg.value)
                if payload is None:
                    logger.error(
                        "message_deserialize_failed",
                        topic=raw_msg.topic,
                        offset=raw_msg.offset,
                    )
                    try:
                        await consumer.commit()
                    except Exception:
                        pass
                    continue

                # Step 3: Dispatch to subclass — payload is guaranteed dict here.
                # Subclass is responsible for publishing to fte.dlq on failure.
                try:
                    await self.process_message(payload, raw_msg.key, raw_msg.topic)
                    await consumer.commit()
                except asyncio.CancelledError:
                    raise  # Never swallow CancelledError
                except Exception as exc:
                    logger.error(
                        "message_processing_failed",
                        topic=raw_msg.topic,
                        offset=raw_msg.offset,
                        error=str(exc),
                        exc_info=True,
                    )
                    # Commit to advance past the failed message.
                    try:
                        await consumer.commit()
                    except Exception:
                        pass

        except asyncio.CancelledError:
            logger.info("consumer_cancelled")
            raise  # Propagate so the worker task finishes cleanly
        except Exception as exc:
            logger.error("consumer_loop_crashed", error=str(exc), exc_info=True)
            raise
        finally:
            await self.stop()

    @abstractmethod
    async def process_message(
        self,
        payload: dict,
        key: Optional[bytes],
        topic: str,
    ) -> None:
        """
        Process a single Kafk
        mit and move past the failed offset.

        Args:
            payload: Deserialized JSON dict from the Kafka message value
            key:     Partition key bytes (typically customer_id or email encoded)
            topic:   Kafka topic the message was consumed from
        """
        ...
