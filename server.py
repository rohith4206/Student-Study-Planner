
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from pathlib import Path
import json
import html

# Get the project folder location
BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "tasks.json"

# Load tasks from JSON
def load_tasks():
    if not DATA_FILE.exists():
        return []

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return []


# Save tasks into JSON
def save_tasks(tasks):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(tasks, file, indent=4)


# Handle website requests
class StudyPlannerHandler(BaseHTTPRequestHandler):

    def send_page(self):
        tasks = load_tasks()

        # Generate HTML for each task
        task_items = ""

        for task in tasks:
            status = "Completed" if task["completed"] else "Pending"
            status_class = "completed" if task["completed"] else "pending"

            task_items += f"""
            <div class="task-card">
                <div class="task-info">
                    <h3>{html.escape(task["subject"])}</h3>
                    <p>{html.escape(task["topic"])}</p>
                    <p>Due: {html.escape(task["date"])}</p>
                    <span class="priority">
                        {html.escape(task["priority"])} Priority
                    </span>
                    <span class="{status_class}">{status}</span>
                </div>

                <div class="task-actions">
                    <form method="POST" action="/complete">
                        <input type="hidden" name="id"
                               value="{task["id"]}">
                        <button type="submit">
                            { "Undo" if task["completed"] else "Complete" }
                        </button>
                    </form>
                </div>
            </div>
            """

        total = len(tasks)
        completed = sum(1 for task in tasks if task["completed"])
        pending = total - completed

        # Calculate progress
        progress = (completed / total * 100) if total else 0

        # Read HTML template
        template_path = BASE_DIR / "index.html"

        with open(template_path, "r", encoding="utf-8") as file:
            page = file.read()

        # Replace placeholders with Python data
        page = page.replace("{{TASKS}}", task_items)
        page = page.replace("{{TOTAL}}", str(total))
        page = page.replace("{{COMPLETED}}", str(completed))
        page = page.replace("{{PENDING}}", str(pending))
        page = page.replace("{{PROGRESS}}", str(round(progress)))

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode("utf-8"))

    def do_GET(self):
        if self.path == "/":
            self.send_page()

        elif self.path == "/style.css":
            css_path = BASE_DIR / "style.css"

            with open(css_path, "rb") as file:
                css = file.read()

            self.send_response(200)
            self.send_header("Content-Type", "text/css")
            self.end_headers()
            self.wfile.write(css)

        else:
            self.send_error(404, "Page not found")

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")
        form_data = parse_qs(body)

        tasks = load_tasks()

        if self.path == "/add":

            subject = form_data.get("subject", [""])[0].strip()
            topic = form_data.get("topic", [""])[0].strip()
            date = form_data.get("date", [""])[0]
            priority = form_data.get("priority", ["Medium"])[0]
            hours = form_data.get("hours", ["1"])[0]

            if subject and topic and date:
                try:
                    study_hours = float(hours)

                    if not 0 < study_hours <= 24:
                        raise ValueError("Invalid hours")

                    new_id = max(
                        (task["id"] for task in tasks),
                        default=0
                    ) + 1

                    new_task = {
                        "id": new_id,
                        "subject": subject,
                        "topic": topic,
                        "date": date,
                        "priority": priority,
                        "hours": study_hours,
                        "completed": False
                    }

                    tasks.append(new_task)
                    save_tasks(tasks)

                except ValueError:
                    pass

        elif self.path == "/complete":

            try:
                task_id = int(form_data.get("id", ["0"])[0])

                for task in tasks:
                    if task["id"] == task_id:
                        task["completed"] = not task["completed"]
                        break

                save_tasks(tasks)

            except ValueError:
                pass

        # Redirect back to homepage
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()


# Start the server
server = HTTPServer(("127.0.0.1", 8000), StudyPlannerHandler)

print("Student Study Planner is running!")
print("Open http://127.0.0.1:8000 in your browser")

try:
    server.serve_forever()
except KeyboardInterrupt:
    print("\nServer stopped.")
finally:
    server.server_close()
