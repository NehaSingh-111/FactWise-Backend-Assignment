
import json
import uuid
from datetime import datetime

from user_base import UserBase
from storage import FileStore


def current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def parse_request(request):
    try:
        data = json.loads(request)
    except (json.JSONDecodeError, TypeError):
        raise ValueError("Request must be a valid JSON string")

    if not isinstance(data, dict):
        raise ValueError("Request must contain a JSON object")

    return data


class User(UserBase):
    """Concrete implementation of user management APIs."""

    def create_user(self, request: str) -> str:
        data = parse_request(request)
        name = data.get("name")
        display_name = data.get("display_name")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Name is required")
        if not isinstance(display_name, str) or not display_name.strip():
            raise ValueError("Display name is required")
        if len(name) > 64:
            raise ValueError("Name cannot exceed 64 characters")
        if len(display_name) > 64:
            raise ValueError("Display name cannot exceed 64 characters")

        users = FileStore.read("users")

        if any(user["name"] == name for user in users):
            raise ValueError("Username already exists")

        user_id = str(uuid.uuid4())
        users.append({
            "id": user_id,
            "name": name,
            "display_name": display_name,
            "description": "",
            "creation_time": current_time()
        })
        FileStore.write("users", users)

        return json.dumps({"id": user_id})

    def list_users(self) -> str:
        users = FileStore.read("users")
        result = [
            {
                "name": user["name"],
                "display_name": user["display_name"],
                "creation_time": user["creation_time"]
            }
            for user in users
        ]
        return json.dumps(result)

    def describe_user(self, request: str) -> str:
        data = parse_request(request)
        user_id = data.get("id")

        user = next(
            (item for item in FileStore.read("users")
             if item["id"] == user_id),
            None
        )

        if user is None:
            raise ValueError("User not found")

        return json.dumps({
            "name": user["name"],
            "description": user.get("description", ""),
            "creation_time": user["creation_time"]
        })

    def update_user(self, request: str) -> str:
        data = parse_request(request)
        user_id = data.get("id")
        updates = data.get("user")

        if not isinstance(updates, dict):
            raise ValueError("'user' must be a JSON object")

        users = FileStore.read("users")
        user = next(
            (item for item in users if item["id"] == user_id),
            None
        )

        if user is None:
            raise ValueError("User not found")

        # Username cannot be updated.
        if "name" in updates and updates["name"] != user["name"]:
            raise ValueError("Username cannot be updated")

        if "display_name" in updates:
            display_name = updates["display_name"]

            if not isinstance(display_name, str) or not display_name.strip():
                raise ValueError("Display name is required")
            if len(display_name) > 128:
                raise ValueError("Display name cannot exceed 128 characters")

            user["display_name"] = display_name

        FileStore.write("users", users)
        return json.dumps({"success": True})

    def get_user_teams(self, request: str) -> str:
        data = parse_request(request)
        user_id = data.get("id")

        users = FileStore.read("users")
        if not any(user["id"] == user_id for user in users):
            raise ValueError("User not found")

        teams = FileStore.read("teams")
        memberships = FileStore.read("team_members")

        team_ids = {
            item["team_id"]
            for item in memberships
            if item["user_id"] == user_id
        }

        result = [
            {
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"]
            }
            for team in teams
            if team["id"] in team_ids
        ]

        return json.dumps(result)
