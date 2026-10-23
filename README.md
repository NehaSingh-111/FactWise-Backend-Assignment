# Team Project Planner

## 1. Project Overview
Team Project Planner is a Django-based backend application for managing users, teams, project boards, and tasks. It provides JSON-based APIs and stores application data in local JSON files inside the `db` directory.

## 2. Technologies Used
- Python 3.10+
- Django 5.2.18
- JSON for API requests and responses
- Local JSON file storage

## 3. Features
- Create, list, describe, and update users.
- Create, list, describe, and update teams.
- Add users to teams, remove team members, and list team members.
- View the teams associated with a user.
- Create and list project boards.
- Add tasks to project boards.
- Update task statuses.
- Close a board only when all its tasks are complete.
- Export board and task details to a text file.

## 4. Project Structure
- `user.py`: User management operations.
- `team.py`: Team and membership operations.
- `project_board.py`: Project board and task operations.
- `storage.py`: Local JSON file storage.
- `planner_config/`: Django project configuration.
- `planner_api/`: Django API routes and request handling.
- `db/`: Runtime JSON data files.
- `out/`: Exported project board reports.
- `manage.py`: Django management utility.
- `requirements.txt`: Python dependencies.

## 5. Setup Instructions
1. Install Python 3.10 or later.
2. Open a terminal in the project directory.
3. Create and activate a virtual environment if needed.
4. Install dependencies:

   `pip install -r requirements.txt`

5. Run Django system checks:

   `python manage.py check`

6. Start the development server:

   `python manage.py runserver`

7. The local API server will be available at `http://127.0.0.1:8000/`.

## 6. API Endpoints
POST is the recommended method for API operations. GET is also supported by the API handler; list operations such as `list_users` and `list_teams` can be called using GET.

- `/api/users/`: User operations.
- `/api/teams/`: Team and membership operations.
- `/api/boards/`: Project board and task operations.

Send the requested operation in the JSON field `action`. For example:

`{"action":"list_users"}`

Create a user example:

`{"action":"create_user","name":"neha","display_name":"Neha Singh"}`

Create a team example:

`{"action":"create_team","name":"Development Team","description":"Team planner","admin":"USER_ID"}`

Create a board example:

`{"action":"create_board","name":"Sprint Board","description":"First board","team_id":"TEAM_ID"}`

Add a task example:

`{"action":"add_task","board_id":"BOARD_ID","title":"Implement Login","description":"Create login functionality","user_id":"USER_ID"}`

Replace the example IDs with IDs returned by the relevant API operations.

Available actions are defined by the concrete service classes in `user.py`, `team.py`, and `project_board.py`.

## 7. Data Storage
The application stores records in JSON files under `db/`. Data files are created as the corresponding operations are performed. The `out/` directory stores generated board reports.

## 8. Design Decisions
- User, team, and project board logic are separated into dedicated classes.
- The provided base classes are extended by concrete implementation classes.
- JSON strings are used for service requests and responses.
- UUIDs are used as record identifiers.
- Input validation checks required values, limits, and relationships between records.
- Board closure is restricted until all associated tasks are complete.
- File writes use a temporary file before replacing the stored JSON file.

## 9. Error Handling
Invalid input and invalid operations return an error response. API clients should check the HTTP status and response body.

## 10. Limitations
This project uses local JSON file storage and is intended as a small assignment application. It does not currently include authentication, authorization, or a frontend interface.
