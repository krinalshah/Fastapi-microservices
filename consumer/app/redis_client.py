import redis

redis_client = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
    decode_responses=True
)

STREAM_NAME = "orders:events"

GROUP_NAME = "reporting-group"

CONSUMER_NAME = "reporting-worker-1"