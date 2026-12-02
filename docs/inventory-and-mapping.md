# Inventory and mapping

A workstation is a collection of dependencies and state, not just a project directory. Inventory the things needed to reproduce a working session before copying them.

## Capture the dependencies

Record the operating system and shell versions, installed applications, command locations, runtime versions, editor extensions, project dependency files, portable engines, build tools, and export templates. Note tools installed outside standard locations.

These read-only examples produce private inventory output:

```powershell
Get-Command git, code, python, node -ErrorAction SilentlyContinue |
    Select-Object Name, Source
code --list-extensions --show-versions
```

VS Code documents extension inventory and installation through its [command-line interface](https://code.visualstudio.com/docs/configure/command-line). Its [Profiles](https://code.visualstudio.com/docs/configure/profiles) and [Settings Sync](https://code.visualstudio.com/docs/configure/settings-sync) can help restore editor preferences; review which data each method includes.

For each project, find dependency manifests, lockfiles, native build requirements, external assets, databases, environment-variable requirements, and launcher scripts. Recreate virtual environments from dependency declarations where possible. A copied environment may embed its original interpreter path.

## Assign one destination per item

Keep the real mapping private. Use actual Windows known-folder locations rather than assuming Desktop or Documents is directly beneath the user profile; these folders may be redirected.

| Category | Fictional source | Destination policy |
| --- | --- | --- |
| Workspace | `C:\Work\ExampleProject` | Selected destination workspace; preserve differing files |
| Editor preferences | Selected user settings | Back up destination settings, then merge reviewed portable preferences |
| Portable engine | Selected engine executable | Dedicated tools folder; record exact version and hash |
| Application state | Application-specific data root | Separate incoming snapshot; activate as one set after validation |
| External assets | An explicitly selected asset folder | One mapped destination; repair only known references |
| Local conversation archive | Application-supported export or closed-state archive | Private archive; no promise of live history import |

Record the item ID, source root, destination root, required/optional status, exclusions, conflict policy, and acceptance check. The [example mapping](../examples/mapping.example.json) illustrates a small schema; its verifier is not an application restore engine.

## Resolve links and omissions

List junctions and symbolic links separately. Decide whether to preserve a link, copy its intended target, or exclude it. Do not silently traverse every link: it can duplicate data or leave the selected scope. Treat cloud placeholders separately from ordinary files and confirm that selected content is locally available.

Record omitted caches, build outputs, credentials, and regenerable dependencies. An explicit exclusion means those files are outside the verified migration scope; it does not mean the whole workstation was reproduced.

## Freeze the capture

Close editors, games, database writers, sync clients, and other applications that modify selected state. For live databases, use the application's supported backup mechanism or a consistent database backup API. Copying database files while they change does not create a dependable snapshot.

Generate relative paths, lengths, and SHA-256 values from the selected stable roots. Record a hash of the manifest itself and keep the approved mapping alongside it. [Get-FileHash](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash?view=powershell-5.1) provides file hashing in Windows PowerShell.

After capture, avoid editing the source snapshot during transfer. If a necessary correction occurs, record a separate, explicit change bound to the original and replacement hashes rather than rewriting the original evidence.
