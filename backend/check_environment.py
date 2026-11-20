import importlib
import importlib.metadata
import platform
import sys


PACKAGES = {
    "pandas": "pandas",
    "numpy": "numpy",
    "scikit-learn": "sklearn",
    "nltk": "nltk",
    "matplotlib": "matplotlib",
    "seaborn": "seaborn",
    "joblib": "joblib",
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "pydantic": "pydantic",
    "requests": "requests",
    "httpx": "httpx",
    "jupyter": "jupyter",
    "wordcloud": "wordcloud",
    "scipy": "scipy",
}


def main():
    print(f"Python: {platform.python_version()}")
    print(f"Executable: {sys.executable}")

    failed = []
    print("Dependencies:")
    for distribution, module in PACKAGES.items():
        try:
            version = importlib.metadata.version(distribution)
            importlib.import_module(module)
            print(f"  {distribution}: {version} (OK)")
        except (importlib.metadata.PackageNotFoundError, ImportError) as error:
            print(f"  {distribution}: ERROR ({error})")
            failed.append(distribution)

    status = "PASS" if not failed else "FAIL"
    print(f"Environment status: {status}")
    if failed:
        print(f"Failed dependencies: {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
