
import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from user import User
from team import Team
from project_board import ProjectBoard


user_service = User()
team_service = Team()
board_service = ProjectBoard()


ALLOWED_METHODS = {
    User: {
        "create_user",
        "list_users",
        "describe_user",
        "update_user",
        "get_user_teams",
    },
    Team: {
        "create_team",
        "list_teams",
        "describe_team",
        "update_team",
        "add_users_to_team",
        "remove_users_from_team",
        "list_team_users",
    },
    ProjectBoard: {
        "create_board",
        "close_board",
        "add_task",
        "update_task_status",
        "list_boards",
        "export_board",
    },
}

LIST_METHODS = {"list_users", "list_teams"}


def handle_request(request, service, method_name=None):
    if request.method not in {"GET", "POST"}:
        return JsonResponse(
            {"error": "Method not allowed"},
            status=405,
        )

    try:
        # Read request data
        if request.method == "GET":
            data = request.GET.dict()
            action = method_name or data.get("action")
        else:
            try:
                data = json.loads(request.body or b"{}")
            except (json.JSONDecodeError, UnicodeDecodeError):
                return JsonResponse(
                    {"error": "Invalid JSON request body"},
                    status=400,
                )

            if not isinstance(data, dict):
                return JsonResponse(
                    {"error": "Request body must be a JSON object"},
                    status=400,
                )

            action = method_name or data.get("action")

        # Validate action
        if not isinstance(action, str) or not action.strip():
            return JsonResponse(
                {"error": "Provide a valid action"},
                status=400,
            )

        action = action.strip()

        # Allow only supported service methods
        permitted = ALLOWED_METHODS.get(type(service), set())

        if action not in permitted:
            return JsonResponse(
                {"error": "Unknown action"},
                status=400,
            )

        method = getattr(service, action)

        # List methods do not accept a JSON argument
        if action in LIST_METHODS:
            result = method()
        else:
            # Remove the API action before calling the service
            payload = {
                key: value
                for key, value in data.items()
                if key != "action"
            }

            result = method(json.dumps(payload))

        # Convert JSON strings to Python objects
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except json.JSONDecodeError:
                return JsonResponse(
                    {
                        "error": (
                            "Service returned an invalid JSON response"
                        )
                    },
                    status=500,
                )

        # Return a valid JSON response
        if isinstance(result, (dict, list)):
            return JsonResponse(
                result,
                safe=isinstance(result, dict),
            )

        return JsonResponse({"result": result}, status=200)

    except (ValueError, TypeError, KeyError) as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=400,
        )

    except Exception:
        return JsonResponse(
            {"error": "Internal server error"},
            status=500,
        )


@csrf_exempt
def users_api(request):
    return handle_request(request, user_service)


@csrf_exempt
def teams_api(request):
    return handle_request(request, team_service)


@csrf_exempt
def boards_api(request):
    return handle_request(request, board_service)
