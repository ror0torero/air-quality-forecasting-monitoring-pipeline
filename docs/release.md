# Release procedure

The Windows release candidate is tagged locally as `v1.0.0-rc.3`. Run these commands in an ordinary PowerShell session with GitHub CLI open to the intended account:

```powershell
gh auth login --hostname github.com --git-protocol https --web
gh api user --jq .login
& .\tools\Publish-Candidate.ps1 -WaitForCI
```

Select **ror0torero** in the official browser sign-in flow. The publishing script checks the active login and repository visibility, creates the private repository if needed, and pushes only the checked main branch and release candidate tag. The wait option checks the hosted Validate run for that exact commit and reports its exit status. Dispatch **Evaluate UCI dataset** on the candidate to reproduce the measured model comparison and download the evaluation artifact. The evaluation workflow uses one fixed public UCI URL and records both the archive digest and the registered manifest digest. Raw data stays out of Git and out of the workflow artifact.

A final release requires a fresh Compose boot, review of the locked and held-out-station results, valid prediction interval coverage evidence, accessibility and offline behavior checks, and a passing hosted Validate workflow. **Create `v1.0.0` only after all of these pass.**
