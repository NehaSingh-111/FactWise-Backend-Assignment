
import json
import uuid
from datetime import datetime
from pathlib import Path

from project_board_base import ProjectBoardBase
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


class ProjectBoard(ProjectBoardBase):
    """Concrete implementation of project boards and tasks."""

    def create_board(self, request: str) -> str:
        data = parse_request(request)
        name = data.get("name")
        description = data.get("description")
        team_id = data.get("team_id")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Board name is required")
        if not isinstance(description, str):
            raise ValueError("Description must be a string")
        if len(name) > 64:
            raise ValueError("Board name cannot exceed 64 characters")
        if len(description) > 128:
            raise ValueError("Description cannot exceed 128 characters")

        teams = FileStore.read("teams")
        if not any(team["id"] == team_id for team in teams):
            raise ValueError("Team not found")

        boards = FileStore.read("boards")
        if any(
            board["team_id"] == team_id and board["name"] == name
            for board in boards
        ):
            raise ValueError("Board name already exists for this team")

        board_id = str(uuid.uuid4())
        boards.append({
            "id": board_id,
            "name": name,
            "description": description,
            "team_id": team_id,
            "creation_time": data.get("creation_time") or current_time(),
            "status": "OPEN",
            "end_time": None
        })
        FileStore.write("boards", boards)

        return json.dumps({"id": board_id})

    def close_board(self, request: str) -> str:
        data = parse_request(request)
        board_id = data.get("id")

        boards = FileStore.read("boards")
        board = next(
            (item for item in boards if item["id"] == board_id),
            None
        )
        if board is None:
            raise ValueError("Board not found")
        if board["status"] != "OPEN":
            raise ValueError("Board is already closed")

        tasks = [
            task for task in FileStore.read("tasks")
            if task["board_id"] == board_id
        ]
        if any(task["status"] != "COMPLETE" for task in tasks):
            raise ValueError("All tasks must be COMPLETE before closing")

        board["status"] = "CLOSED"
        board["end_time"] = current_time()
        FileStore.write("boards", boards)

        return json.dumps({"success": True})

    def add_task(self, request: str) -> str:
        data = parse_request(request)
        title = data.get("title")
        description = data.get("description")
        user_id = data.get("user_id")
        board_id = data.get("board_id")

        if not isinstance(title, str) or not title.strip():
            raise ValueError("Task title is required")
        if not isinstance(description, str):
            raise ValueError("Description must be a string")
        if len(title) > 64:
            raise ValueError("Task title cannot exceed 64 characters")
        if len(description) > 128:
            raise ValueError("Description cannot exceed 128 characters")

        boards = FileStore.read("boards")
        board = next(
            (item for item in boards if item["id"] == board_id),
            None
        )
        if board is None:
            raise ValueError("Board not found")
        if board["status"] != "OPEN":
            raise ValueError("Tasks can only be added to OPEN boards")

        users = FileStore.read("users")
        if not any(user["id"] == user_id for user in users):
            raise ValueError("User not found")

        memberships = FileStore.read("team_members")
        if not any(
            item["team_id"] == board["team_id"]
            and item["user_id"] == user_id
            for item in memberships
        ):
            raise ValueError("Task user must belong to the board's team")

        tasks = FileStore.read("tasks")
        if any(
            task["board_id"] == board_id and task["title"] == title
            for task in tasks
        ):
            raise ValueError("Task title already exists for this board")

        task_id = str(uuid.uuid4())
        tasks.append({
            "id": task_id,
            "board_id": board_id,
            "title": title,
            "description": description,
            "user_id": user_id,
            "creation_time": data.get("creation_time") or current_time(),
            "status": "OPEN"
        })
        FileStore.write("tasks", tasks)

        return json.dumps({"id": task_id})

    def update_task_status(self, request: str):
        data = parse_request(request)
        task_id = data.get("id")
        status = data.get("status")

        if status not in {"OPEN", "IN_PROGRESS", "COMPLETE"}:
            raise ValueError("Invalid task status")

        tasks = FileStore.read("tasks")
        task = next(
            (item for item in tasks if item["id"] == task_id),
            None
        )
        if task is None:
            raise ValueError("Task not found")

        boards = FileStore.read("boards")
        board = next(
            (item for item in boards if item["id"] == task["board_id"]),
            None
        )
        if board is None:
            raise ValueError("Task's board not found")
        if board["status"] != "OPEN":
            raise ValueError("Cannot update tasks on a closed board")

        task["status"] = status
        FileStore.write("tasks", tasks)

        return json.dumps({"success": True})

    def list_boards(self, request: str) -> str:
        data = parse_request(request)
        team_id = data.get("id")

        teams = FileStore.read("teams")
        if not any(team["id"] == team_id for team in teams):
            raise ValueError("Team not found")

        boards = FileStore.read("boards")
        result = [
            {"id": board["id"], "name": board["name"]}
            for board in boards
            if board["team_id"] == team_id and board["status"] == "OPEN"
        ]
        return json.dumps(result)

    def export_board(self, request: str) -> str:
        data = parse_request(request)
        board_id = data.get("id")

        boards = FileStore.read("boards")
        board = next(
            (item for item in boards if item["id"] == board_id),
            None
        )
        if board is None:
            raise ValueError("Board not found")

        tasks = [
            task for task in FileStore.read("tasks")
            if task["board_id"] == board_id
        ]
        users = FileStore.read("users")
        user_lookup = {user["id"]: user for user in users}

        output_dir = Path(__file__).resolve().parent / "out"
        output_dir.mkdir(parents=True, exist_ok=True)

        filename = f"board_{board_id}.txt"
        output_path = output_dir / filename

        lines = [
            f"PROJECT BOARD: {board['name']}",
            "=" * 60,
            f"Description: {board['description']}",
            f"Status: {board['status']}",
            f"Created: {board['creation_time']}",
            f"Closed: {board.get('end_time') or 'Not closed'}",
            "",
            f"TASKS ({len(tasks)})",
            "-" * 60
        ]

        if not tasks:
            lines.append("No tasks have been added yet.")
        else:
            for index, task in enumerate(tasks, start=1):
                user = user_lookup.get(task["user_id"], {})
                lines.extend([
                    f"{index}. {task['title']}",
                    f"   Description: {task['description']}",
                    f"   Assigned to: {user.get('display_name', 'Unknown')}",
                    f"   Status: {task['status']}",
                    f"   Created: {task['creation_time']}",
                    ""
                ])

        output_path.write_text("\n".join(lines), encoding="utf-8")

        return json.dumps({"out_file": filename})
