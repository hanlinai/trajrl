"""TrajRL SN11 validator."""
import os

__version__ = "1.0.1"


def release_version() -> str:
    """The version this validator reports: the image's release (TRAJRL_VALIDATOR_VERSION) when an image sets it,
    else this package's. One number for operators, logs and the provider's validator roster."""
    return os.environ.get("TRAJRL_VALIDATOR_VERSION", "").strip() or __version__
