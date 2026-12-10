from pathlib import Path


def main() -> None:
    required = [Path("README.md"), Path("pyproject.toml"), Path("src/xagusd_intelligence")]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise SystemExit(f"missing required project paths: {missing}")
    print("System integrity paths validated.")


if __name__ == "__main__":
    main()

