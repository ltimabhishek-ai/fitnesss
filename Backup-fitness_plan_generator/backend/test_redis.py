import redis

# Connect to Redis (host 'localhost' and port '6379' for the Docker container)
client = redis.StrictRedis(host='localhost', port=6379, db=0)

# Test Redis connection
try:
    response = client.ping()
    print("Connected to Redis:", response)
except redis.ConnectionError as e:
    print("Could not connect to Redis:", e)
