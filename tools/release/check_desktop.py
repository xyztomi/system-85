"""Build both app references and run one isolated Avalonia process per app."""
import subprocess

from build_installers import REPO, dotnet_sdk


def main():
    dotnet, env = dotnet_sdk()
    project = REPO / "tools/layout/LayoutChecks.csproj"
    subprocess.run([dotnet, "build", str(project), "-c", "Release"], env=env, check=True)
    harness = project.parent / "bin/Release/net8.0/LayoutChecks.dll"
    for app in ("installer", "webcam"):
        subprocess.run([dotnet, str(harness), app], env=env, check=True, timeout=60)


if __name__ == "__main__":
    main()
