import docker
from src.db import SessionLocal

# Docker client
docker_client = docker.from_env()

# Port pool
port_pool = set(range(25565, 26000))

#SQLAlchemy session
db_session = SessionLocal()