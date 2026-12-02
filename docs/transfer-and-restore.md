# Transfer and restore

Keep an immutable source snapshot, a private incoming area, and the destination's live state separate. A retry should resume copying or verification without overwriting new destination work.

## Copy into an incoming area

After setting up authenticated access, a manual Robocopy example might look like this:

```powershell
$source = '\\SOURCE-PC\MigrationReadOnly\ExampleProject'
$incoming = 'D:\PrivateMigration\Incoming\ExampleProject'
$log = 'D:\PrivateMigration\Reports\copy-project.log'

# Create the private Incoming and Reports folders before running this command.
& robocopy.exe $source $incoming /E /Z /COPY:DAT /DCOPY:DAT /XJ /R:2 /W:3 /NP ('/LOG:' + $log)
$copyExit = $LASTEXITCODE
if ($copyExit -ge 8) { throw 'Copy needs review; inspect the private log before retrying.' }
```

Use this only with an incoming destination whose existing contents you intend to update. It is not a conflict-safe live-workspace restore: Robocopy can replace differing incoming files. The example copies data and timestamps, excludes junction traversal, permits restartable copies, and bounds retries. Review [Microsoft's Robocopy reference](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/robocopy) for option and exit-code meanings. Avoid `/MIR` and `/PURGE` for preservation-oriented migrations because they can remove destination content.

A successful copy command is not hash verification. Verify every required selected file against the same frozen inventory. Keep missing files, changed bytes, excluded content, and copy failures distinguishable in the report. A small manifest tool does not preserve NTFS permissions, alternate data streams, or every form of Windows metadata unless it explicitly implements them.

## Make retries predictable

A custom orchestrator should journal the approved manifest hash and completed stages. On retry, confirm that hash before trusting previous progress. Recheck incomplete files; do not infer correctness solely from size, timestamp, or a prior copy exit code.

Treat transfer verification, tool restoration, and application acceptance as separate states. A failed import should rerun validation without repeating a completed restore. Store unexpected exceptions in a bounded report with the stage and script line so a failure does not erase the evidence collected earlier.

These orchestration rules are design guidance. The reference verifier in this repository does not perform the copy or maintain a restore journal.

## Restore with explicit conflict rules

For each destination file:

1. If absent, copy it from verified incoming data.
2. If identical, leave it alone.
3. If different, preserve it and report the conflict unless a reviewed category-specific policy permits replacement after backup.

Install applications through their supported installers. Record actual installer and dependency exit codes; a manual sign-in reminder is a different kind of result from a failed installer.

Restore portable editor preferences selectively. Preserve destination-generated runtime commands and managed configuration that point into the new installation. Limit path changes to approved settings, build tasks, and launcher files. Back up each changed file and record the old/new paths; avoid blanket search-and-replace across source code, assets, saves, or archives.

## Select whole application state sets

Save indexes, transaction manifests, generation folders, backups, and companion files may form one consistency boundary. Do not merge two unrelated save directories file by file.

Validate a complete incoming set while the application is closed. Preserve the existing destination set under a separate name, prepare the incoming set outside the live path, and activate it with a checked same-volume operation. Record a committed receipt only after activation succeeds. A retry must recognize that receipt and preserve progress made since activation.

Use application-specific migration mechanisms when available. The reference file verifier does not establish that a set of save files is semantically valid.
