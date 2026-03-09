"""
Kafka topic definitions for Customer Success FTE.
All topics follow the fte.* namespace convention.
"""

import os

# ============================================================
# Topic Names
# ============================================================
TOPIC_INBOUND = os.environ.get("KAFKA_INBOUND_TOPIC", "fte.tickets.incoming")
TOPIC_ESCALATIONS = os.environ.get("KAFKA_ESCALATIONS_TOPIC", "fte.escalations")
TOPIC_METRICS = os.environ.get("KAFKA_METRICS_TOPIC", "fte.metrics")
TOPIC_DLQ = os.environ.get("KAFKA_DLQ_TOPIC", "fte.dlq")

ALL_TOPICS = [TOPIC_INBOUND, TOPIC_ESCALATIONS, TOPIC_METRICS, TOPIC_DLQ]

# ============================================================
# Topic Configuration
# ============================================================
TOPIC_CONFIG = {
    TOPIC_INBOUND: {
        "num_partitions": 10,
        "replication_factor": 1,  # Set to 3 in production
    },
    TOPIC_ESCALATIONS: {
        "num_partitions": 5,
        "replication_factor": 1,
    },
    TOPIC_METRICS: {
        "num_partitions": 3,
        "replication_factor": 1,
    },
    TOPIC_DLQ: {
        "num_partitions": 3,
        "replication_factor": 1,
    },
}
