# Local snapshot and GitHub publication

The supplied `Group_52_HydroTrace.bundle` contains AI-attributed scaffold, lab-evidence and report-detail updates on branch `main`. The original scaffold is tagged `assignment-1`; the lab-evidence update is tagged `prayogshala-evidence`. It is a local artifact, not proof of student contributions or a GitHub upload. The ZIP contains the readable source and evidence without hidden Git internals.

To recover the history, run this from the directory containing the bundle, choosing a new destination:

```bash
git clone Group_52_HydroTrace.bundle HydroTrace-team
cd HydroTrace-team
git log --oneline --decorate
```

Members should make their own reviewed changes with their actual Git identities and record real commit IDs. Keep the original AI attribution. Create a GitHub repository in the intended team account through GitHub, then replace the bundle remote with your actual URL:

```bash
git remote set-url origin https://github.com/YOUR_ACCOUNT/YOUR_REPOSITORY.git
```

After filling the team details, adding genuine evidence, running tests and regenerating the report, commit the final reviewed version. The initial tag is only a scaffold snapshot. If the initial tag has not been published, move the local tag to the actual final Phase I commit before first publication:

```bash
git tag -f assignment-1
git push -u origin main
git push origin assignment-1
```

Do not force-update a shared/published tag without team agreement; preserve it and coordinate the final snapshot process if someone already published it. Verify that the faculty can access the repository, the README works from a fresh clone, and no private data or credentials have been committed. Use this same repository for Phase II and preserve the submitted Phase I snapshot.

If using the source ZIP without the bundle, initialize a repository and honestly describe the initial commit as an AI-assisted scaffold. Do not generate fake member commits or backdated ownership history.
