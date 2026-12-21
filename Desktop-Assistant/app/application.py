from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent


def load_application_environment() -> None:
    desktop_env = ROOT_DIR / ".env"
    backend_env = ROOT_DIR.parent / "Backend" / ".env"
    if desktop_env.exists():
        load_dotenv(desktop_env)
    if backend_env.exists():
        load_dotenv(backend_env)
