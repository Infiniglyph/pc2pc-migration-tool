# Validation and troubleshooting

Validate increasingly expensive stages. Keep success, failure, and manual acceptance separate so a remaining sign-in does not look like a corrupted transfer.

## Acceptance stages

| Stage | Evidence | What it does not establish |
| --- | --- | --- |
| File transfer | Selected paths, lengths, hashes, required-file coverage | Application compatibility or correct account access |
| Tool setup | Commands found, expected versions, installer results | Working project dependencies |
| Editor setup | Extension inventory and reviewed settings | Correct external tool paths or credentials |
| Project preflight | Dependency imports, isolated parser/build/import checks | Full interactive behavior |
| User acceptance | Open, edit, build, run, save, close, reopen | Every rarely used project or integration |

Record unsupported or untested projects explicitly. Do not describe a workstation as fully restored merely because copying completed.

## Use isolated project checks

Copy the project into a disposable scratch directory. Redirect application-data locations into that scratch area for the child process and use application-specific user-directory isolation where supported. Restore the parent environment afterward. Inspect editor plugins and import hooks first: an import can execute project-provided code.

For a reviewed Godot project, a manual preflight can use:

```powershell
& 'C:\Tools\Godot\Godot.exe' --headless --editor --path 'D:\PrivateMigration\Scratch\ExampleProject' --import
```

Set up isolation before running the command. An editor import is not a full game launch, but it writes import caches and may execute editor tooling. Check the child exit status and error output. Godot documents these flags in its [command-line tutorial](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html).

## Windows PowerShell 5.1 pitfalls

Test the exact supported shell, including invocation through `powershell.exe -File`.

- Resolve script-relative defaults in the script body before use, rather than assuming parameter-default evaluation will provide the intended script directory.
- Assign parsed JSON to a variable and then enumerate its elements deliberately. Confirm array shape using a fixture with more than one entry.
- Capture native stderr and the actual exit code. Native stderr can become PowerShell error records; it is not automatically proof of failure.
- Preserve process lifetime while waiting for redirected child processes. In affected Windows PowerShell 5.1 patterns, acquiring the process handle before waiting avoids a missing exit code. Test both zero and nonzero exits, and dispose the process object. Microsoft's [Process.WaitForExit documentation](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.process.waitforexit) explains waiting and retained process information.
- Put top-level diagnostic reporting around validation stages. Record the stage, exception type, error identifier, and script line; avoid serializing raw arguments or private source snippets.

These are implementation considerations for your own orchestration. The included reference verifier is Python-based.

## Long paths include descendants

A short scratch root can contain a descendant longer than a legacy Windows API limit. Test enumeration, copy, hashing, and cleanup independently; success in one operation does not prove the next supports the same paths.

For compatible Windows APIs, extended local paths use `\\?\` and extended UNC paths use `\\?\UNC\`. Not every application handles these forms. Review [Microsoft's path-length documentation](https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation).

Before recursive scratch cleanup, normalize absolute paths and verify that the target is strictly beneath the dedicated scratch base, is not the base itself, and is not a linked root. Do not pass an unchecked computed path to deletion. A short root may still need long-path-aware recursive cleanup because its children are long.

## Make failure reports useful

Keep the full local log private. A shareable status report can include a bounded excerpt of relevant errors and nearby context, with credential-like assignments removed. Distinguish a parser failure from an unrelated warning even if the process returned zero. Record timeouts and missing exit codes explicitly.

After checks pass, verify one representative project interactively and test save/relaunch behavior using a preserved copy. Confirm external assets, shortcuts, private repository access, and any local services used in daily work.
