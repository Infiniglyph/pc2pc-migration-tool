# Contributing

Keep contributions generic and test them with synthetic files in a temporary
directory. Do not submit real migration manifests, filenames from personal
collections, machine inventories, account details, network addresses, logs,
credentials, application histories, saves, or transfer packages.

Before opening a pull request:

1. Run `python -m unittest discover -s tests -v`.
2. Run `python scripts/check_publication.py`.
3. Review the exact Git diff, including filenames and examples.
4. State which operating systems and Python versions you actually tested.

The publication check is a limited automated check. A human must still review
content for personal information and secrets. Test fixtures must be invented;
do not redact a real transcript or log and treat it as a public fixture.

Keep migration data outside the repository. The ignore rules are an extra
guard and do not prevent `git add --force` or remove data from existing commits.
Document any feature's failure behavior, conflict handling, and recovery path.
