# Privacy and local archives

Keep the public reference repository separate from the private migration package. Publish generic instructions and fictional fixtures; retain actual manifests, logs, backups, and application state in a private location.

## Data that needs review

File paths and inventories can reveal project names, document titles, account names, installed applications, extension choices, and network layout. Reports may contain source snippets or request details. A checksum manifest protects integrity; it does not anonymize those fields or prove who created the snapshot.

Do not include authentication stores, browser profiles, private keys, access tokens, credential-manager exports, environment files, or real application configuration in public examples. Reauthenticate on the destination using supported sign-in flows.

A useful public example contains invented paths such as `C:\Work\ExampleProject`, placeholder hosts such as `SOURCE-PC`, and disposable fixture content created specifically for testing. Keep generated inventories and diagnostic output out of version control.

## Conversation history is application-specific

A local conversation archive may be useful for reference without being a supported import into another installation. Session files, attachment folders, and application databases can depend on account identity, schema versions, runtime-managed indexes, and generated paths.

Prefer an application's supported export/import flow. If only an archive is possible, label it as an archive and preserve it separately from the destination's live configuration. Do not replace a fresh application's databases or generated tool configuration simply to make old history appear.

Close the application before copying state unless it provides a consistent backup mechanism. For databases, include the complete supported backup result rather than assuming a single database file is sufficient while the application is running.

Treat conversation archives and attachments as private content. An archive's successful checksum verification establishes copied bytes, not successful restoration into an application or access to its linked external resources.

## Review before publishing

Review both tracked files and any files about to be added. Check for actual user paths, hostnames, network addresses, project names, private configuration, credentials, transcripts, manifests, backup payloads, and generated reports. A filename exclusion list helps prevent accidents, but it cannot replace inspecting the exact publication contents.
