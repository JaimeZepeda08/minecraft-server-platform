from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
import enum

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(30), unique=True, nullable=False)
    email = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    tier_id = Column(Integer, ForeignKey("user_tiers.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    servers = relationship("Server", back_populates="owner")
    tier = relationship("UserTier", back_populates="users")


class Server(Base):
    __tablename__ = "servers"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(50), unique=True, nullable=False)
    container_name = container_name = Column(String(100), nullable=True)
    port = Column(Integer) # gets dynamically assigned when starting up container
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="servers")
    world = relationship("World", uselist=False, back_populates="server", cascade="all, delete-orphan")


class GameMode(enum.Enum):
    SURVIVAL = "survival"
    CREATIVE = "creative"
    ADVENTURE = "adventure"

class World(Base):
    __tablename__ = "worlds"

    id = Column(Integer, primary_key=True)
    server_id = Column(Integer, ForeignKey("servers.id"), nullable=False, unique=True)
    seed = Column(String(50), nullable=True)
    game_mode = Column(Enum(GameMode), default=GameMode.SURVIVAL)  # survival, creative, adventure   
    max_players = Column(Integer, default=3)
    cheats_enabled = Column(Integer, default=0) # 0 = False, 1 = True
    created_at = Column(DateTime, default=datetime.utcnow)

    server = relationship("Server", back_populates="world")


class UserTier(Base):
    __tablename__ = "user_tiers"

    id = Column(Integer, primary_key=True)
    tier_name = Column(String(10), unique=True, nullable=False)
    max_servers = Column(Integer, default=1)
    max_players_per_server = Column(Integer, default=3)
    max_ram = Column(String(10), default="1G")
    price_per_month = Column(Integer, default=0) # Price in cents

    users = relationship("User", back_populates="tier")
