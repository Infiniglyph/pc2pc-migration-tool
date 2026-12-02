"""PC2PC reference inventory/checksum verifier. Never copies or removes data."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

SCHEMA_VERSION = 1
CHUNK_BYTES = 1024 * 1024


class InventoryError(ValueError):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InventoryError("Duplicate JSON object key")
        result[key] = value
    return result


def read_json(path):
    with open(native(path), encoding="utf-8-sig") as stream:
        return json.load(stream, object_pairs_hook=unique_object)


def native(path):
    text = os.path.abspath(os.fspath(path))
    if os.name == "nt" and not text.startswith("\\\\?\\"):
        return "\\\\?\\UNC\\" + text[2:] if text.startswith("\\\\") else "\\\\?\\" + text
    return text


def linked(info):
    # Windows name-surrogate tags identify junctions/symlinks; cloud-file
    # placeholders are not mistaken for links. Opening them may hydrate data.
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_reparse_tag", 0) & 0x20000000)


def safe_ancestors(path):
    current = Path(os.path.abspath(path))
    while True:
        try:
            if linked(os.stat(native(current), follow_symlinks=False)):
                raise InventoryError("Symbolic-link/junction path component rejected")
        except FileNotFoundError:
            pass
        if current == current.parent:
            break
        current = current.parent


def relative_path(value):
    if not isinstance(value, str) or not value or "\\" in value or value.startswith("/"):
        raise InventoryError("Manifest paths must be relative forward-slash paths")
    reserved = {"CON", "PRN", "AUX", "NUL"} | {f"{prefix}{n}" for prefix in ("COM", "LPT") for n in range(1, 10)}
    for part in value.split("/"):
        if part in ("", ".", "..") or part.rstrip(" .") != part or any(c in part for c in ':\x00<>"|?*') or any(ord(c) < 32 for c in part):
            raise InventoryError("Unsafe or ambiguous manifest path")
        if part.split(".", 1)[0].upper() in reserved:
            raise InventoryError("Reserved Windows filename in manifest")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", value):
        raise InventoryError("Invalid mapping item id")
    return value


def keys(value, expected):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise InventoryError("Unexpected schema fields")


def load_mapping(path):
    data = read_json(path)
    keys(data, ("schema_version", "items"))
    if type(data["schema_version"]) is not int or data["schema_version"] != SCHEMA_VERSION or not isinstance(data["items"], list) or not data["items"]:
        raise InventoryError("Unsupported mapping schema")
    base, result, ids = Path(os.path.abspath(path)).parent, [], set()
    for item in data["items"]:
        keys(item, ("id", "source", "destination"))
        name = identifier(item["id"])
        if name.casefold() in ids:
            raise InventoryError("Duplicate/colliding mapping id")
        ids.add(name.casefold())
        entry = {"id": name}
        for role in ("source", "destination"):
            value = item[role]
            if not isinstance(value, str) or not value.strip() or "\x00" in value:
                raise InventoryError("Invalid local directory mapping")
            entry[role] = Path(os.path.abspath(base / value))
        result.append(entry)
    # All source and copy roots must be distinct and non-overlapping. This
    # prevents accidentally reporting an in-place check as copy verification.
    roots = [os.path.normcase(str(item[role])) for item in result for role in ("source", "destination")]
    for index, root in enumerate(roots):
        for other in roots[index + 1:]:
            try:
                common = os.path.commonpath((root, other))
            except ValueError:
                continue  # Different Windows drives do not overlap.
            if common in (root, other):
                raise InventoryError("Overlapping mapped directory roots")
    return sorted(result, key=lambda item: item["id"].casefold())


def signature(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def walk(root, exclusions=()):
    safe_ancestors(root)
    if not os.path.isdir(native(root)):
        raise InventoryError("A mapped directory is missing")
    files, directories, aliases = {}, set(), set()
    pending = [(root, "")]
    excluded = set(exclusions)
    while pending:
        directory, prefix = pending.pop()
        with os.scandir(native(directory)) as children:
            for child in children:
                path = root / prefix / child.name
                relative = relative_path((prefix + "/" + child.name).lstrip("/"))
                info = child.stat(follow_symlinks=False)
                if linked(info):
                    raise InventoryError("Symbolic link/junction rejected in mapped directory")
                if relative in excluded:
                    if not stat.S_ISREG(info.st_mode):
                        raise InventoryError("Excluded output path is not a regular file")
                    continue
                alias = relative.casefold()
                if alias in aliases:
                    raise InventoryError("Case-colliding directory entries")
                aliases.add(alias)
                if stat.S_ISDIR(info.st_mode):
                    directories.add(relative)
                    pending.append((path, relative))
                elif stat.S_ISREG(info.st_mode):
                    files[relative] = signature(os.stat(native(path), follow_symlinks=False))
                else:
                    raise InventoryError("Special file rejected in mapped directory")
    return files, directories


def hash_stable(path):
    before = os.stat(native(path), follow_symlinks=False)
    if linked(before) or not stat.S_ISREG(before.st_mode):
        raise InventoryError("File became a link or special file")
    digest = hashlib.sha256()
    with open(native(path), "rb") as stream:
        if signature(before) != signature(os.fstat(stream.fileno())):
            raise InventoryError("Source changed before opening")
        while data := stream.read(CHUNK_BYTES):
            digest.update(data)
        if signature(before) != signature(os.fstat(stream.fileno())):
            raise InventoryError("Source changed while hashing")
    if signature(before) != signature(os.stat(native(path), follow_symlinks=False)):
        raise InventoryError("Source changed after hashing")
    return digest.hexdigest(), signature(before)


def create(mapping_path, output):
    mapping, items = load_mapping(mapping_path), []
    fences = []
    output = Path(os.path.abspath(output))
    safe_ancestors(output)
    if os.path.lexists(native(output)):
        raise InventoryError("Inventory output already exists; refusing to overwrite")
    if not output.parent.is_dir():
        raise InventoryError("Inventory output parent must already exist")
    for item in mapping:
        root, exclusions = item["source"], []
        try:
            output_relative = output.relative_to(root).as_posix()
        except ValueError:
            pass
        else:
            exclusions = [relative_path(output_relative)]
        before, directories = walk(root, exclusions)
        records, captured = [], {}
        for relative in sorted(before, key=str.casefold):
            digest, info = hash_stable(root / relative)
            if info != before[relative]:
                raise InventoryError("Source changed since directory scan")
            captured[relative] = info
            records.append({"path": relative, "bytes": info[2], "sha256": digest})
        after, after_directories = walk(root, exclusions)
        if after != captured or directories != after_directories:
            raise InventoryError("Source tree changed during inventory")
        items.append({"id": item["id"], "directories": sorted(directories, key=str.casefold), "files": records, "excluded_paths": exclusions})
        fences.append((root, exclusions, captured, directories))
    for root, exclusions, captured, directories in fences:
        final, final_directories = walk(root, exclusions)
        if final != captured or final_directories != directories:
            raise InventoryError("An earlier source changed before inventory publication")
    inventory = {"schema_version": SCHEMA_VERSION, "algorithm": "sha256", "items": items}
    encoded = (json.dumps(inventory, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    # Exclusive creation: this tool never overwrites or deletes an inventory.
    # A failed disk write may leave a partial output; verification rejects it.
    with open(native(output), "xb") as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    return summary("created", inventory)


def validate_inventory(data):
    keys(data, ("schema_version", "algorithm", "items"))
    if type(data["schema_version"]) is not int or data["schema_version"] != SCHEMA_VERSION or data["algorithm"] != "sha256" or not isinstance(data["items"], list) or not data["items"]:
        raise InventoryError("Unsupported inventory schema")
    ids = set()
    for item in data["items"]:
        keys(item, ("id", "directories", "files", "excluded_paths"))
        name = identifier(item["id"])
        if name.casefold() in ids:
            raise InventoryError("Duplicate inventory item id")
        ids.add(name.casefold())
        if not all(isinstance(item[key], list) for key in ("directories", "files", "excluded_paths")):
            raise InventoryError("Inventory paths must be arrays")
        aliases, directories = set(), set()
        entries = [(relative, "directory") for relative in item["directories"]]
        for file in item["files"]:
            keys(file, ("path", "bytes", "sha256"))
            if type(file["bytes"]) is not int or file["bytes"] < 0 or not isinstance(file["sha256"], str) or not re.fullmatch("[0-9a-f]{64}", file["sha256"]):
                raise InventoryError("Invalid file length/checksum")
            entries.append((file["path"], "file"))
        entries.extend((relative, "excluded") for relative in item["excluded_paths"])
        for relative, kind in entries:
            relative_path(relative)
            if relative.casefold() in aliases:
                raise InventoryError("Duplicate/colliding inventory path")
            aliases.add(relative.casefold())
            if kind == "directory":
                directories.add(relative)
        for relative, _ in entries:
            parent = relative.rpartition("/")[0]
            if parent and parent not in directories:
                raise InventoryError("Inventory path lacks its declared parent directory")
    return data


def verify(mapping_path, inventory_path):
    mapping = load_mapping(mapping_path)
    inventory = validate_inventory(read_json(inventory_path))
    if {item["id"] for item in mapping} != {item["id"] for item in inventory["items"]}:
        raise InventoryError("Mapping and inventory item ids differ")
    destinations = {item["id"]: item["destination"] for item in mapping}
    fences = []
    for item in inventory["items"]:
        root = destinations[item["id"]]
        before, directories = walk(root, item["excluded_paths"])
        if set(before) != {file["path"] for file in item["files"]} or directories != set(item["directories"]):
            raise InventoryError("Copy directory membership differs from inventory")
        for file in item["files"]:
            digest, info = hash_stable(root / file["path"])
            if digest != file["sha256"] or info[2] != file["bytes"] or info != before[file["path"]]:
                raise InventoryError("Copy file differs from inventory")
        after, after_directories = walk(root, item["excluded_paths"])
        if before != after or directories != after_directories:
            raise InventoryError("Copy changed during verification")
        fences.append((root, item["excluded_paths"], before, directories))
    for root, exclusions, before, directories in fences:
        final, final_directories = walk(root, exclusions)
        if final != before or final_directories != directories:
            raise InventoryError("An earlier copy changed before verification finished")
    return summary("verified", inventory)


def summary(status, inventory):
    return {"status": status, "schema_version": SCHEMA_VERSION, "items": len(inventory["items"]),
            "files": sum(len(item["files"]) for item in inventory["items"]),
            "directories": sum(len(item["directories"]) for item in inventory["items"]),
            "bytes": sum(file["bytes"] for item in inventory["items"] for file in item["files"])}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("create", help="Create a new immutable checksum inventory")
    make.add_argument("--mapping", required=True, type=Path)
    make.add_argument("--output", required=True, type=Path)
    check = commands.add_parser("verify", help="Read-only verification of an already copied destination")
    check.add_argument("--mapping", required=True, type=Path)
    check.add_argument("--inventory", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = create(args.mapping, args.output) if args.command == "create" else verify(args.mapping, args.inventory)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"status": "failed", "command": args.command, "error": str(error)}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
