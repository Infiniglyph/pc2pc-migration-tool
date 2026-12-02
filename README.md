# PC2PC migration tool

A small reference verifier and practical guide for moving a Windows developer workstation over Wi-Fi. The workflow keeps folder destinations explicit, verifies copied content, preserves destination conflicts, and separates file transfer from application acceptance.

The repository contains generic documentation, fictional examples, and a Python standard-library tool for file manifests. It contains no workstation backup, credentials, personal inventory, conversation archive, or application save data.

## What is automated

The reference tool inventories selected folders and checks copied files against a manifest. See its command-line help and the [example mapping](examples/mapping.example.json) before using it:

```powershell
python tools/migration_manifest.py --help
```

Copy the example mapping to a private directory and replace its source/destination paths. Relative paths resolve from the mapping file's directory. All selected source and destination roots must be distinct and non-overlapping, including across different mapping items. With a reviewed private mapping, the commands are:

```powershell
python tools/migration_manifest.py create --mapping 'D:\PrivateMigration\mapping.json' --output 'D:\PrivateMigration\inventory.json'
# Copy the selected source data to the mapped destinations separately.
python tools/migration_manifest.py verify --mapping 'D:\PrivateMigration\mapping.json' --inventory 'D:\PrivateMigration\inventory.json'
```

`create` refuses an existing output file. Its stable-tree checks detect observed changes while hashing; they do not create an atomic filesystem snapshot. Close applications or prepare a consistent snapshot before inventorying their state. `verify` checks file paths, byte lengths, SHA-256 values, and empty directories, and reports extra or missing entries. Links and junctions are rejected. The inventory records relative names rather than absolute source roots, but those names can still be private. Exit code `0` means the requested check passed, `1` means an inventory or validation failure, and `2` means invalid command-line usage. Preserve the original inventory for transfer retries.

## What remains manual

You choose the migration scope, close applications, provision network access, copy files, install tools, resolve conflicts, select complete save sets, reconnect accounts, and remove temporary access. This repository does not install applications, create users or shares, copy a workstation, rewrite project files, restore saves, or import an application's conversation history.

## Workflow

1. **Inventory and map.** Identify projects, runtimes, editor settings, external assets, application data, links, and launchers. Assign each item one destination and a restore policy.
2. **Capture a stable snapshot.** Close writers, save a private mapping, and generate a file inventory. Freeze the snapshot and record its manifest hash.
3. **Transfer with retries.** Copy into a private incoming area using bounded retries. Preserve existing destination files. Verify against the same snapshot after every interrupted transfer.
4. **Restore deliberately.** Install identified tools, restore portable settings, repair approved paths, and choose complete application save sets while retaining the previous destination state.
5. **Validate in stages.** Check hashes, commands, extensions, dependencies, isolated project imports, and finally interactive application behavior.
6. **Remove temporary access.** Revoke only the accounts, sessions, shares, and permissions recorded as migration-owned. Retain private backups until acceptance is complete.

## Read the guide

| Document | Purpose |
| --- | --- |
| [Inventory and mapping](docs/inventory-and-mapping.md) | Decide what moves and where it belongs |
| [Transfer and restore](docs/transfer-and-restore.md) | Keep copying resumable and restoration conflict-safe |
| [Validation and troubleshooting](docs/validation-and-troubleshooting.md) | Separate transfer success from a working workstation |
| [Temporary access and cleanup](docs/temporary-access-cleanup.md) | Create a narrow, reversible access boundary |
| [Privacy and local archives](docs/privacy-and-archives.md) | Keep private migration data separate from public examples |

## Before using the examples

Use a trusted local network and a separate private directory for generated manifests and reports. Filenames, paths, extension lists, and diagnostic logs can reveal private information even when file contents are absent. Do not commit generated migration output to this repository.

Start with disposable folders containing a deliberate destination conflict, a long nested path, a missing file, and an interrupted copy. Confirm the resulting reports before using real data. Keep the source intact until the destination passes your acceptance checks.

All hostnames and paths in the documentation are placeholders. Adapt them to your environment; command examples are not a complete migration script.

## Development

The reference tool requires Python 3.11 or newer and has no third-party dependencies.
Run the synthetic checks before using or modifying it:

```powershell
python -m unittest discover -s tests -v
python scripts/check_publication.py
```

Continuous integration runs the checks on Windows and Linux with Python 3.11.
The publication check enforces a small file allowlist and flags a few secret-like
patterns; it does not replace a manual privacy review. See [CONTRIBUTING.md](CONTRIBUTING.md).

Licensed under the [MIT License](LICENSE).
