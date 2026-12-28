import redis

redis_client = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
    decode_responses=True
)

STREAM_NAME = "orders:events" # Identifies where messages are stored.

GROUP_NAME = "reporting-group" # A consumer group allows multiple workers to process messages from the same Redis Stream.

CONSUMER_NAME = "reporting-worker-1" # This identifies an individual worker inside the consumer group.