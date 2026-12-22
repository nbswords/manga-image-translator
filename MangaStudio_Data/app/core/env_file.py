import os
import shutil


def create_env_file_if_missing(project_base_dir: str) -> None:
    """Copies examples/Example.env to .env, unless the project already has one."""
    env_path = os.path.join(project_base_dir, ".env")
    if not os.path.exists(env_path):
        shutil.copyfile(os.path.join(project_base_dir, "examples", "Example.env"), env_path)
