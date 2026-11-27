
import os
import sys
import json
import time
import shlex
import urllib.request
import urllib.error
from urllib.parse import urlparse

# ==================================================
# DEV POLER CLI
# Developer Discovery Terminal
# ==================================================

API = "https://athulcode.pythonanywhere.com"


# ---------------- COLORS ----------------

class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    GREEN = "\033[92m"
    CYAN = "\033[96m"
    BLUE = "\033[94m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    WHITE = "\033[97m"
    MAGENTA = "\033[95m"
    GRAY = "\033[90m"


def color(text, code):
    return f"{code}{text}{C.RESET}"


def line():
    print(color("─" * 58, C.GRAY))


def logo():
    print()
    print(color("  ██████╗ ███████╗██╗   ██╗", C.CYAN))
    print(color("  ██╔══██╗██╔════╝██║   ██║", C.CYAN))
    print(color("  ██║  ██║█████╗  ██║   ██║", C.BLUE))
    print(color("  ██║  ██║██╔══╝  ╚██╗ ██╔╝", C.BLUE))
    print(color("  ██████╔╝███████╗ ╚████╔╝ ", C.MAGENTA))
    print(color("  ╚═════╝ ╚══════╝  ╚═══╝  ", C.MAGENTA))
    print()
    print(color("  DEVPOLER", C.BOLD + C.WHITE))
    print(color("  Developer Discovery Terminal", C.GRAY))
    print(color("  Version 1.0.0", C.DIM))
    print()


# ---------------- OUTPUT HELPERS ----------------

def success(message):
    print(color("[OK] ", C.GREEN) + message)


def error(message):
    print(color("[ERROR] ", C.RED) + message)


def info(message):
    print(color("[INFO] ", C.CYAN) + message)


def warning(message):
    print(color("[WARN] ", C.YELLOW) + message)


def loading(message):
    print(color("[...] ", C.BLUE) + message)


# ---------------- HTTP CLIENT ----------------

def api_request(path, method="GET", data=None):

    url = API + path

    headers = {
        "User-Agent": "DevPoler-CLI/1.0",
        "Accept": "application/json"
    }

    body = None

    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        url,
        data=body,
        headers=headers,
        method=method
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))
            return response.status, result

    except urllib.error.HTTPError as e:
        try:
            result = json.loads(e.read().decode("utf-8"))
        except Exception:
            result = {"error": str(e)}

        return e.code, result

    except urllib.error.URLError as e:
        raise ConnectionError(str(e.reason))

    except TimeoutError:
        raise ConnectionError("Request timed out")

    except json.JSONDecodeError:
        raise ConnectionError("API returned invalid JSON")


# ---------------- API STATUS ----------------

def check_api():

    loading("Connecting to DevPoler API...")

    try:
        status, result = api_request(
            "/view-dev/__devpoler_health_probe__"
        )

        if status in (200, 404):
            success("API is online")
            print(color(f"  Server: {API}", C.GRAY))
            return True

        error(f"Unexpected API status: {status}")
        return False

    except Exception as e:
        error(f"API connection failed: {e}")
        return False


# ---------------- GITHUB PORTFOLIO ----------------

def get_repo_details(repo_url):

    parsed = urlparse(repo_url)

    if parsed.scheme != "https" or parsed.hostname != "github.com":
        return None

    parts = parsed.path.strip("/").split("/")

    if len(parts) != 2:
        return None

    owner, repo = parts

    if not all(parts):
        return None

    # Try main first, then master
    for branch in ("main", "master"):

        raw_url = (
            f"https://raw.githubusercontent.com/"
            f"{owner}/{repo}/{branch}/details.json"
        )

        try:
            req = urllib.request.Request(
                raw_url,
                headers={"User-Agent": "DevPoler-CLI/1.0"}
            )

            with urllib.request.urlopen(req, timeout=12) as response:
                details = json.loads(
                    response.read().decode("utf-8")
                )

            if isinstance(details, dict):
                return details

        except Exception:
            continue

    return None


# ---------------- DISPLAY PORTFOLIO ----------------

def show_developer(username):

    username = username.strip().lower()

    if not username:
        error("Username required")
        return

    loading(f"Searching for developer '{username}'...")

    try:
        status, result = api_request(
            f"/view-dev/{username}"
        )

    except Exception as e:
        error(f"Could not reach API: {e}")
        return

    if status == 404:
        error("Developer not found")
        info("Check the username or register the developer.")
        return

    if status != 200 or not result.get("success"):
        error(result.get("error", "Failed to retrieve developer"))
        return

    developer = result.get("developer", {})
    repo_url = developer.get("repourl", "")

    if not isinstance(repo_url, str):
        error("Invalid repository information")
        return

    success(f"Developer found: {username}")

    print()
    line()
    print(color("  DEVELOPER PROFILE", C.BOLD + C.MAGENTA))
    line()

    loading("Fetching GitHub details.json...")

    details = get_repo_details(repo_url)

    if not details:
        warning("details.json unavailable")
        print()
        print(color(f"  Username: {username}", C.WHITE))
        print(color(f"  Repository: {repo_url}", C.CYAN))
        print()
        info("Create details.json in the repository root")
        line()
        return

    name = details.get("name", username)
    title = details.get("title", "Developer")
    bio = details.get("bio", "No biography provided.")

    print()
    print(color(f"  {name}", C.BOLD + C.WHITE))
    print(color(f"  {title}", C.CYAN))
    print()
    print(color("  ABOUT", C.BOLD + C.YELLOW))
    print(f"  {bio}")

    # PROJECTS
    projects = details.get("projects", [])

    if isinstance(projects, list):
        print()
        print(color("  PROJECTS", C.BOLD + C.YELLOW))

        for project in projects:
            if not isinstance(project, dict):
                continue

            project_name = project.get("name", "Unnamed")
            description = project.get("description", "")
            url = project.get("url", "")

            print(color(f"  > {project_name}", C.GREEN))
            if description:
                print(f"    {description}")
            if url:
                print(color(f"    {url}", C.BLUE))

    # SKILLS
    skills = details.get("skills", [])

    if isinstance(skills, list):
        print()
        print(color("  SKILLS", C.BOLD + C.YELLOW))
        print("  " + color(" | ".join(
            str(s) for s in skills
            if isinstance(s, str)
        ), C.CYAN))

    # ACHIEVEMENTS
    achievements = details.get("achievements", [])

    if isinstance(achievements, list) and achievements:
        print()
        print(color("  ACHIEVEMENTS", C.BOLD + C.YELLOW))

        for achievement in achievements:
            if isinstance(achievement, str):
                print(color(f"  * {achievement}", C.GREEN))

    # GITHUB
    github = details.get("github", repo_url)

    print()
    line()
    print(color(f"  GitHub: {github}", C.BLUE))

    contact = details.get("contact", {})

    if isinstance(contact, dict):
        email = contact.get("email")
        if isinstance(email, str) and email:
            print(color(f"  Email: {email}", C.WHITE))

    print()
    success("Portfolio loaded successfully")
    line()


# ---------------- REGISTER ----------------

def register_developer():

    print()
    print(color("  DEVELOPER REGISTRATION", C.BOLD + C.MAGENTA))
    line()

    username = input(color("  Choose username: ", C.CYAN)).strip()
    repo_url = input(color("  GitHub repo URL: ", C.CYAN)).strip()

    if not username or not repo_url:
        error("All fields are required")
        return

    loading("Registering developer...")

    try:
        status, result = api_request(
            "/register-dev",
            method="POST",
            data={
                "username": username,
                "repourl": repo_url
            }
        )

        if status == 201 and result.get("success"):
            success("Registration successful!")
            print(color(
                f"  Your DevPoler username: {username}",
                C.GREEN
            ))
            print(color(
                f"  Try: see {username}",
                C.CYAN
            ))

        else:
            error(result.get("error", "Registration failed"))

    except Exception as e:
        error(f"Registration failed: {e}")


# ---------------- HELP ----------------

def show_help():

    print()
    print(color("  DEVPOLER COMMANDS", C.BOLD + C.MAGENTA))
    line()

    commands = [
        ("help", "Show available commands"),
        ("see <username>", "View a developer portfolio"),
        ("register", "Register your GitHub repository"),
        ("api", "Check API connectivity"),
        ("clear", "Clear terminal"),
        ("exit", "Exit DevPoler")
    ]

    for command, description in commands:
        print(
            color(f"  {command:<22}", C.GREEN)
            + color(description, C.WHITE)
        )

    line()
    print()


# ---------------- CLI ENGINE ----------------

def run_cli():

    os.system("")

    logo()
    check_api()
    show_help()

    while True:

        try:
            command = input(
                color("\ndevpoler", C.BOLD + C.CYAN)
                + color("@terminal", C.GRAY)
                + color(":~$ ", C.GREEN)
            ).strip()

            if not command:
                continue

            try:
                args = shlex.split(command)
            except ValueError:
                error("Invalid command syntax")
                continue

            action = args[0].lower()

            if action in ("exit", "quit"):
                print(color("\nGoodbye, developer! 👋\n", C.CYAN))
                break

            elif action == "help":
                show_help()

            elif action == "see":
                if len(args) < 2:
                    error("Usage: see <username>")
                else:
                    show_developer(args[1])

            elif action == "register":
                register_developer()

            elif action == "api":
                check_api()

            elif action == "clear":
                os.system("cls" if os.name == "nt" else "clear")
                logo()

            else:
                error(f"Unknown command: {action}")
                info("Type 'help' to see available commands")

        except KeyboardInterrupt:
            print(color("\n\nUse 'exit' to close DevPoler.", C.YELLOW))

        except EOFError:
            print("\nGoodbye!")
            break


if __name__ == "__main__":
    run_cli()
