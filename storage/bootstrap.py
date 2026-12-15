"""First-start provisioning for the installation operator's user directory.

Only package-owned, explicitly listed sample assets are copied. Existing
collections and settings are never merged, replaced or removed. A receipt
records a one-time provisioning attempt before any collection files are
created; removing a sample therefore does not cause it to reappear.

The configured host user directory is the trusted administrator root. Links
and reparse points below that root are rejected. Like the library reader,
this is not a sandbox against concurrent hostile local filesystem changes.
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import stat
import sys

LOGGER = logging.getLogger("Wulfgaard Works")
SYSTEM_NAME = "wulfgaard_works"
SYSTEM_FOLDER = "__wulfgaard_works"
SCHEMA_VERSION = 1
PACKAGE_ROOT = Path(__file__).resolve().parents[1]
# Distribution-owned allowlist; no workflow, configuration or network input
# can add source or destination paths. New starter collections get a new ID.
STARTERS = (
    ("assembler-demo", "ASSEMBLER DEMO", (
        "appearance/hair/color.txt",
        "environment/weather.txt",
        "wardrobe/formal.txt",
    )),
    ("assembler-essentials", "ASSEMBLER ESSENTIALS", (
        "aesthetic/direction.txt",
        "aesthetic/medium.txt",
        "aesthetic/palette.txt",
        "aesthetic/texture.txt",
        "appearance/details.txt",
        "appearance/expression.txt",
        "appearance/eyes.txt",
        "appearance/hair/color.txt",
        "appearance/hair/style.txt",
        "composition/arrangement.txt",
        "composition/framing.txt",
        "composition/perspective.txt",
        "composition/pose.txt",
        "details/accents.txt",
        "details/material.txt",
        "details/pattern.txt",
        "environment/architecture.txt",
        "environment/interior.txt",
        "environment/natural.txt",
        "environment/urban.txt",
        "environment/weather.txt",
        "lighting/atmospheric.txt",
        "lighting/cinematic.txt",
        "lighting/natural.txt",
        "lighting/studio.txt",
        "subjects/creatures.txt",
        "subjects/occupations.txt",
        "subjects/still-life.txt",
        "subjects/vehicles.txt",
        "templates/landscape.txt",
        "templates/portrait.txt",
        "templates/science-fiction.txt",
        "wardrobe/casual.txt",
        "wardrobe/fantasy.txt",
        "wardrobe/formal.txt",
        "wardrobe/futuristic.txt",
    )),
)


class ProvisioningError(RuntimeError):
    """Unsafe, unavailable or unsupported storage; registration can continue."""


def _info(path: Path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if (stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
        raise ProvisioningError(f"Link or reparse point not allowed: {path}")
    return info


def _directory(path: Path, *, create: bool = True) -> Path:
    info = _info(path)
    if info is None and create:
        try:
            path.mkdir()
        except FileExistsError:
            # A parallel startup may have created it; validate the actual entry.
            pass
        info = _info(path)
    if info is None or not stat.S_ISDIR(info.st_mode):
        raise ProvisioningError(f"Expected a directory: {path}")
    return path


def _read_regular(path: Path, limit: int) -> bytes:
    info = _info(path)
    if info is None or not stat.S_ISREG(info.st_mode):
        raise ProvisioningError(f"Expected a regular file: {path}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ProvisioningError(f"File exceeds provisioning size limit: {path}")
    return data


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(_read_regular(path, 64 * 1024).decode("utf-8"))
    except (ValueError, UnicodeError) as exc:
        raise ProvisioningError(f"Invalid initialization JSON: {path}") from exc
    if not isinstance(data, dict):
        raise ProvisioningError(f"Expected a JSON object: {path}")
    return data


def _create_json(path: Path, data: dict) -> bool:
    # Exclusive creation, never an open-for-write or replacement of an
    # existing file. Serialize before claiming the filename.
    payload = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    try:
        stream = path.open("xb")
    except FileExistsError:
        return False
    with stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    return True


def _system_root(host) -> Path:
    configured = Path(os.path.abspath(host.get_user_directory()))
    expected = configured / SYSTEM_FOLDER
    # Current ComfyUI exposes the system-user API. The same directory
    # convention works on older hosts that expose only get_user_directory.
    get_system = getattr(host, "get_system_user_directory", None)
    if callable(get_system):
        actual = Path(os.path.abspath(get_system(SYSTEM_NAME)))
        if actual != expected:
            raise ProvisioningError("Host system directory differs from the configured user root")
    # The user root itself is administrator-configured and may be relocated
    # or linked. Do not follow links among extension-managed descendants.
    configured.mkdir(parents=True, exist_ok=True)
    root = configured.resolve(strict=True)
    return _directory(root / SYSTEM_FOLDER)


def _source_payloads(package_root: Path, name: str, paths: tuple[str, ...]):
    base = _directory(package_root / "example_libraries", create=False)
    base = _directory(base / name, create=False)
    payloads = []
    total = 0
    for relative in paths:
        parts = relative.split("/")
        parent = base
        for part in parts[:-1]:
            parent = _directory(parent / part, create=False)
        data = _read_regular(parent / parts[-1], 10 * 1024 * 1024)
        total += len(data)
        if total > 64 * 1024 * 1024:
            raise ProvisioningError("Starter source exceeds total size limit")
        payloads.append((parts, data))
    return payloads


def _provision_starter(libraries: Path, receipts: Path, package_root: Path,
                       starter_id: str, name: str, paths: tuple[str, ...]) -> str:
    receipt = receipts / f"{starter_id}.json"
    if _info(receipt) is not None:
        data = _read_json(receipt)
        if (type(data.get("schema_version")) is not int
                or data["schema_version"] != SCHEMA_VERSION
                or data.get("collection") != name
                or data.get("state") not in ("existing_collection", "installation_attempted")):
            raise ProvisioningError(f"Unrecognized provisioning receipt: {receipt}")
        return "already_initialized"

    target = libraries / name
    if _info(target) is not None:
        _directory(target, create=False)
        # Preserve even an empty or customized preexisting collection.
        _create_json(receipt, {"schema_version": SCHEMA_VERSION,
                               "collection": name, "state": "existing_collection"})
        return "preserved_existing"

    # Preflight the complete distribution allowlist before making a claim.
    # A missing package asset must not mark the starter as attempted.
    payloads = _source_payloads(package_root, name, paths)
    if not _create_json(receipt, {"schema_version": SCHEMA_VERSION,
                                  "collection": name, "state": "installation_attempted"}):
        return "already_initialized"
    try:
        target.mkdir()  # Exclusive root claim; no merging into existing data.
    except FileExistsError:
        _directory(target, create=False)
        return "preserved_existing"
    for parts, data in payloads:
        parent = target
        for part in parts[:-1]:
            parent = _directory(parent / part)
        with (parent / parts[-1]).open("xb") as stream:
            stream.write(data)
    LOGGER.info("[Wulfgaard Works] Installed starter library: %s", name)
    return "installed"


def initialize_storage(host, *, package_root: Path = PACKAGE_ROOT) -> dict[str, str]:
    """Provision known starters once; return a status for each collection.

    Raises on unsafe paths, malformed/unsupported config, or I/O errors.
    The startup wrapper logs failures without disabling registered nodes.
    An interrupted copy is deliberately not merged/retried automatically.
    """
    root = _system_root(host)
    config = root / "config.json"
    if _info(config) is None:
        _create_json(config, {"schema_version": SCHEMA_VERSION})
    settings = _read_json(config)
    if type(settings.get("schema_version")) is not int or settings["schema_version"] != SCHEMA_VERSION:
        raise ProvisioningError(f"Unsupported storage configuration schema: {config}")
    libraries = _directory(_directory(root / "assembler") / "libraries")
    receipts = _directory(root / "initialization")
    return {starter_id: _provision_starter(libraries, receipts, Path(package_root),
                                            starter_id, name, paths)
            for starter_id, name, paths in STARTERS}


def initialize_on_startup() -> None:
    # ComfyUI loads folder_paths before importing custom node packages.
    # Do not import the host or touch a user directory in standalone tests
    # or when a developer imports the package outside a running host.
    host = sys.modules.get("folder_paths")
    if host is None:
        return
    try:
        initialize_storage(host)
    except Exception as exc:
        LOGGER.warning("[Wulfgaard Works] Storage initialization incomplete: %s. "
                       "Instruments remain available; see docs/ASSEMBLER-STORAGE.md.", exc)
