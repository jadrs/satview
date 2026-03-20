import json
import os

_REQUIRED_KEYS = {
    "paths": ["cache", "downloads", "locations"],
    "ingestors": [],
}


def load_dotenv(path=None):
    """Load a .env file into os.environ without overriding existing variables.

    Resolution order for the file path:
    1. Explicit ``path`` argument
    2. ``.env`` in the current working directory

    Lines starting with ``#`` are treated as comments. Both plain ``KEY=value``
    and shell ``export KEY="value"`` formats are accepted. Existing environment
    variables are never overwritten, so values set before the process starts
    (e.g. in the shell or CI) take priority.
    """
    if path is None:
        path = os.path.join(os.getcwd(), ".env")
    if not os.path.exists(path):
        return
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:]
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def load_config(path=None):
    """Load configuration from an explicit path, env var, or default.

    Resolution order:
    1. Explicit ``path`` argument (e.g. from --config CLI flag)
    2. SATVIEW_CONFIG environment variable
    3. ``config.json`` in the current working directory
    """
    if path is None:
        path = os.environ.get("SATVIEW_CONFIG", "config.json")
    path = os.path.abspath(path)
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Config file not found: {path}. "
            f"Set the SATVIEW_CONFIG environment variable or pass --config."
        )
    with open(path, "r") as fh:
        cfg = json.load(fh)

    # Validate required top-level and nested keys
    for section, subkeys in _REQUIRED_KEYS.items():
        if section not in cfg:
            raise ValueError(
                f"Config is missing required section '{section}'. "
                f"Check your config file: {path}"
            )
        for key in subkeys:
            if key not in cfg[section]:
                raise ValueError(
                    f"Config section '{section}' is missing required key '{key}'. "
                    f"Check your config file: {path}"
                )

    return cfg
