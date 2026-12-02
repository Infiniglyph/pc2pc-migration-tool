# Temporary access and cleanup

Network access should have a defined owner, scope, and removal plan. This repository provides guidance only; it does not create or remove accounts, shares, permissions, or sessions.

## Prepare narrow access

Use a trusted private network and authenticated Windows sharing. Share selected migration roots rather than an entire drive or user profile. Give the transfer identity read access to source data. If progress reports must return to the source, use a separate narrowly scoped writable report directory.

SMB share access and filesystem permissions are separate checks; both must permit the intended operation. Microsoft documents share creation and access options in [New-SmbShare](https://learn.microsoft.com/en-us/powershell/module/smbshare/new-smbshare).

If an existing account cannot provide suitable network authentication, a temporary ordinary local account can be an explicit option. Obtain its password through a local secure prompt, keep it out of scripts, command-line arguments, logs, and transcripts, and set an expiry. Do not add administrator membership or broadly relax guest access and security policies. Review [New-LocalUser](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.localaccounts/new-localuser?view=powershell-5.1) and use an elevated local session only for the administrative operations that require it.

Before changes, journal the exact computer, account name, account SID, migration owner marker, share names and roots, and each filesystem permission grant. Write planned operations before applying them, then record the results. Refuse to take over a preexisting unrelated account or share merely because its name matches.

Verify access with the intended identity: reading the selected roots should succeed, while writing source data should not be allowed. If a writable status directory exists, a unique empty probe there can test that one capability. Do not test it by modifying source documents.

## Remove only migration-owned access

After transfer verification and destination acceptance:

1. Compare the journal with current account SIDs, share roots, and permissions. Stop if a name now identifies a different object.
2. Disable the owned temporary account and close only its relevant network sessions.
3. Remove only the recorded migration-owned shares or grants. Keep unrelated shares and access entries.
4. Remove explicit permissions belonging to the recorded temporary SID at the journaled roots. Preserve other permissions added since setup.
5. Remove the owned temporary account and verify the expected shares and grants are absent.
6. Keep the cleanup result and private migration backups until the workstation is accepted.

An original ACL snapshot is useful audit evidence, but blindly restoring it can erase legitimate changes made after setup. Prefer removing the exact migration-owned entries. Cleanup should be repeatable: an already absent owned share or account is a completed step, while a replacement object with a different identity requires review.

Use Microsoft's [Remove-SmbShare reference](https://learn.microsoft.com/en-us/powershell/module/smbshare/remove-smbshare) when planning share removal. Removing an SMB share stops that access path; it does not require deleting the underlying source files.

Retire temporary credentials and destination connections after cleanup. Keep an independent source backup until you are satisfied with the destination; access cleanup and backup deletion are separate decisions.
