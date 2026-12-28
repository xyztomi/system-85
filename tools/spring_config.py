"""Pinned spring dependencies and required standalone test inventory."""
import subprocess

UNICORN = "2.1.4"
PYELFTOOLS = "0.32"
REQUIRED_TESTS = 5
WORKFLOW_TESTS = 5

if __name__ == "__main__":
    subprocess.run(["uv", "pip", "install", "--only-binary", ":all:", "--target",
                    "developer/out/spring-deps", f"unicorn=={UNICORN}", f"pyelftools=={PYELFTOOLS}"],
                   check=True)
