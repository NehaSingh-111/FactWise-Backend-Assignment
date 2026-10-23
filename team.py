
import json
import uuid
from datetime import datetime

from team_base import TeamBase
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


class Team(TeamBase):
    """Concrete implementation of team management APIs."""

    def create_team(self, request: str) -> str:
        data = parse_request(request)
        name = data.get("name")
        description = data.get("description")
        admin = data.get("admin")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Team name is required")
        if not isinstance(description, str):
            raise ValueError("Description is required")
        if not isinstance(admin, str) or not admin.strip():
            raise ValueError("Admin user ID is required")
        if len(name) > 64:
            raise ValueError("Team name cannot exceed 64 characters")
        if len(description) > 128:
            raise ValueError("Description cannot exceed 128 characters")

        users = FileStore.read("users")
        if not any(user["id"] == admin for user in users):
            raise ValueError("Admin user not found")

        teams = FileStore.read("teams")
        if any(team["name"] == name for team in teams):
            raise ValueError("Team name already exists")

        team_id = str(uuid.uuid4())
        teams.append({
            "id": team_id,
            "name": name,
            "description": description,
            "creation_time": current_time(),
            "admin": admin
        })

        FileStore.write("teams", teams)

        memberships = FileStore.read("team_members")
        memberships.append({
            "team_id": team_id,
            "user_id": admin
        })
        FileStore.write("team_members", memberships)

        return json.dumps({"id": team_id})

    def list_teams(self) -> str:
        teams = FileStore.read("teams")
        result = [
            {
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"],
                "admin": team["admin"]
            }
            for team in teams
        ]
        return json.dumps(result)

    def describe_team(self, request: str) -> str:
        data = parse_request(request)
        team_id = data.get("id")

        team = next(
            (item for item in FileStore.read("teams")
             if item["id"] == team_id),
            None
        )

        if team is None:
            raise ValueError("Team not found")

        return json.dumps({
            "name": team["name"],
            "description": team["description"],
            "creation_time": team["creation_time"],
            "admin": team["admin"]
        })

    def update_team(self, request: str) -> str:
        data = parse_request(request)
        team_id = data.get("id")
        updates = data.get("team")

        if not isinstance(updates, dict):
            raise ValueError("'team' must be a JSON object")

        teams = FileStore.read("teams")
        team = next(
            (item for item in teams if item["id"] == team_id),
            None
        )

        if team is None:
            raise ValueError("Team not found")

        name = updates.get("name", team["name"])
        description = updates.get("description", team["description"])
        admin = updates.get("admin", team["admin"])

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Team name is required")
        if not isinstance(description, str):
            raise ValueError("Description must be a string")
        if len(name) > 64:
            raise ValueError("Team name cannot exceed 64 characters")
        if len(description) > 128:
            raise ValueError("Description cannot exceed 128 characters")

        if any(
            other["id"] != team_id and other["name"] == name
            for other in teams
        ):
            raise ValueError("Team name already exists")

        users = FileStore.read("users")
        if not isinstance(admin, str) or not admin.strip() or not any(
            user["id"] == admin for user in users
        ):
            raise ValueError("Admin user not found")

        team["name"] = name
        team["description"] = description
        team["admin"] = admin
        FileStore.write("teams", teams)

        memberships = FileStore.read("team_members")
        if not any(
            item["team_id"] == team_id and item["user_id"] == admin
            for item in memberships
        ):
            memberships.append({
                "team_id": team_id,
                "user_id": admin
            })
            FileStore.write("team_members", memberships)

        return json.dumps({"success": True})

    def add_users_to_team(self, request: str) -> str:
        data = parse_request(request)
        team_id = data.get("id")
        user_ids = data.get("users")

        if not isinstance(user_ids, list):
            raise ValueError("'users' must be a list")

        if len(user_ids) > 50:
            raise ValueError("Cannot add more than 50 users at once")

        # Validate each ID before using set(), so unhashable values
        # such as lists and dictionaries are rejected safely.
        if any(
            not isinstance(uid, str) or not uid.strip()
            for uid in user_ids
        ):
            raise ValueError("Every user ID must be a non-empty string")

        if len(set(user_ids)) != len(user_ids):
            raise ValueError("Duplicate user IDs are not allowed")

        teams = FileStore.read("teams")
        if not any(team["id"] == team_id for team in teams):
            raise ValueError("Team not found")

        users = FileStore.read("users")
        existing_user_ids = {user["id"] for user in users}

        if any(uid not in existing_user_ids for uid in user_ids):
            raise ValueError("One or more users were not found")

        memberships = FileStore.read("team_members")
        current_members = {
            item["user_id"]
            for item in memberships
            if item["team_id"] == team_id
        }

        new_ids = [
            uid for uid in user_ids
            if uid not in current_members
        ]

        if len(current_members) + len(new_ids) > 50:
            raise ValueError("A team cannot have more than 50 users")

        for uid in new_ids:
            memberships.append({
                "team_id": team_id,
                "user_id": uid
            })

        FileStore.write("team_members", memberships)
        return json.dumps({"success": True})

    def remove_users_from_team(self, request: str) -> str:
        data = parse_request(request)
        team_id = data.get("id")
        user_ids = data.get("users")

        if not isinstance(user_ids, list):
            raise ValueError("'users' must be a list")

        if len(user_ids) > 50:
            raise ValueError("Cannot remove more than 50 users at once")

        # Validate IDs before checking duplicates.
        if any(
            not isinstance(uid, str) or not uid.strip()
            for uid in user_ids
        ):
            raise ValueError("Every user ID must be a non-empty string")

        if len(set(user_ids)) != len(user_ids):
            raise ValueError("Duplicate user IDs are not allowed")

        teams = FileStore.read("teams")
        team = next(
            (item for item in teams if item["id"] == team_id),
            None
        )

        if team is None:
            raise ValueError("Team not found")

        if team["admin"] in user_ids:
            raise ValueError("Cannot remove the team admin")

        memberships = FileStore.read("team_members")

        for uid in user_ids:
            if not any(
                item["team_id"] == team_id and item["user_id"] == uid
                for item in memberships
            ):
                raise ValueError(
                    f"User {uid} is not a member of this team"
                )

        memberships = [
            item for item in memberships
            if not (
                item["team_id"] == team_id
                and item["user_id"] in user_ids
            )
        ]

        FileStore.write("team_members", memberships)
        return json.dumps({"success": True})

    def list_team_users(self, request: str) -> str:
        data = parse_request(request)
        team_id = data.get("id")

        teams = FileStore.read("teams")
        if not any(team["id"] == team_id for team in teams):
            raise ValueError("Team not found")

        memberships = FileStore.read("team_members")
        users = FileStore.read("users")

        member_ids = {
            item["user_id"]
            for item in memberships
            if item["team_id"] == team_id
        }

        result = [
            {
                "id": user["id"],
                "name": user["name"],
                "display_name": user["display_name"]
            }
            for user in users
            if user["id"] in member_ids
        ]

        return json.dumps(result)
