from flask import Blueprint, request, jsonify
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from src.config import docker_client, port_pool, db_session
from src.models import User, Server, World, GameMode

bp = Blueprint("routes", __name__)

# ================ SERVER ================
 
@bp.route("/server", methods=["POST"])
def create_minecraft_server():
    data = request.get_json()
    username = data.get("username")
    server_name = data.get("server_name")
    seed = data.get("seed")
    game_mode = data.get("game_mode", GameMode.SURVIVAL)
    cheats_enabled = int(data.get("cheats_enabled", 0))

    user = db_session.query(User).filter(User.username == username).first()
    if not user:
        return f"User {username} not found.", 404

    port = port_pool.pop() # get an arbitrary port from the available pool

    try:
        # Save server and world 
        server = Server(user_id=user.id, name=server_name, container_name=f"{user.username}.{server_name}", port=port)
        db_session.add(server)
        db_session.commit()
        db_session.refresh(server)

        world = World(server_id=server.id, seed=seed, game_mode=game_mode, cheats_enabled=cheats_enabled)
        db_session.add(world)
        db_session.commit()
        db_session.refresh(world)

        # start docker container
        docker_client.containers.run(
            "itzg/minecraft-server:java25-graalvm",
            detach=True,
            name=server.container_name,
            ports={25565: port},
            environment={
                "EULA": "TRUE",
                "LEVEL_SEED": seed,
                "MODE": game_mode,
                "ALLOW_CHEATS": "TRUE" if cheats_enabled else "FALSE"
            },
            restart_policy={"Name": "unless-stopped"},
            volumes={server.container_name: {"bind": "/data", "mode": "rw"}}
        )
    except Exception:
        # Remove DB entries if container fails
        try:
            db_session.delete(world)
            db_session.delete(server)
            db_session.commit()
        except SQLAlchemyError:
            db_session.rollback()

        port_pool.add(port) # add port back because it wasn't used
        return "Failed to create server", 500

    return jsonify({
        "container_name": server.container_name,
        "port": port
    }), 201

@bp.route("/server/<int:server_id>", methods=["DELETE"])
def delete_minecraft_server(server_id):
    data = request.get_json()
    username = data.get("username")  # or get from auth/session

    # Fetch user
    user = db_session.query(User).filter(User.username == username).first()
    if not user:
        return f"User {username} not found.", 404

    # Fetch server
    server = db_session.query(Server).filter(Server.id == server_id, Server.user_id == user.id).first()
    if not server:
        return "Server not found or not owned by user", 404

    port = server.port
    container_name = server.container_name
    volume_name = container_name

    # Delete container
    try:
        container = docker_client.containers.get(container_name)
        container.stop()
        container.remove()
    except Exception:
        pass  # container may not exist, ignore

    # Delete volume
    try:
        volume = docker_client.volumes.get(volume_name)
        volume.remove(force=True)
    except Exception:
        pass  # volume may not exist, ignore

    # Delete server (World will cascade)
    try:
        db_session.delete(server)
        db_session.commit()
        port_pool.add(port) # add port back to pool to be used again
    except Exception:
        db_session.rollback()
        return "Failed to delete server", 500

    return jsonify({"message": "Server deleted", "port_released": port}), 200

# ================ USER ================

@bp.route("/users", methods=["POST"])
def create_user():
    data = request.json
    username = data.get("username")
    email = data.get("email")
    password = data.get("password") 
    tier_id = data.get("tier_id") 

    if not username or not email or not password:
        return jsonify({"error": "username, email, and password are required"}), 400

    user = User(
        username=username,
        email=email,
        password=password,
        tier_id=tier_id
    )

    try:
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
    except IntegrityError:
        db_session.rollback()
        return jsonify({"error": "Username or email already exists"}), 409

    return jsonify({
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "tier_name": user.tier.tier_name,
        "created_at": user.created_at.isoformat()
    }), 201

@bp.route("/users", methods=["GET"])
def get_all_users():
    users = db_session.query(User).all()
    result = []
    for user in users:
        result.append({
            "id": user.id,
            "username": user.username,
            "password": user.password, # needs to be changed later (using Auth0)
            "email": user.email,
            "tier_id": user.tier_id,
            "created_at": user.created_at.isoformat()
        })
    return jsonify(result), 200

@bp.route("/users/<int:user_id>/servers", methods=["GET"])
def get_user_servers(user_id):
    user = db_session.query(User).filter(User.id == user_id).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    servers_list = []
    for server in user.servers:
        world = server.world
        servers_list.append({
            "id": server.id,
            "name": server.name,
            "port": server.port,
            "created_at": server.created_at.isoformat(),
            "world": {
                "id": world.id,
                "seed": world.seed,
                "game_mode": world.game_mode.value,
                "max_players": world.max_players,
                "cheats_enabled": bool(world.cheats_enabled),
                "created_at": world.created_at.isoformat()
            } if world else None
        })

    return jsonify(servers_list), 200