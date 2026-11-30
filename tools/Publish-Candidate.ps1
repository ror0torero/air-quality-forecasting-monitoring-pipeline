[CmdletBinding(SupportsShouldProcess)]
param([switch]$WaitForCI)

$ErrorActionPreference = 'Stop'
$repo = 'ror0torero/air-quality-forecasting-monitoring-pipeline'
$url = "https://github.com/$repo.git"

function Invoke-Checked([string]$Command, [string[]]$Arguments) {
    $output = & $Command @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Command failed. Check the command output in this shell." }
    $output
}

Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $identity = Invoke-Checked 'gh' @('api', 'user', '--jq', '.login')
    if ($identity -cne 'ror0torero') { throw 'Sign in to GitHub CLI as ror0torero before publishing.' }

    $branch = Invoke-Checked 'git' @('branch', '--show-current')
    if ($branch -cne 'main' -or (Invoke-Checked 'git' @('status', '--porcelain'))) {
        throw 'Publishing requires a clean check out of main.'
    }
    $head = Invoke-Checked 'git' @('rev-parse', 'HEAD')
    $tags = @(Invoke-Checked 'git' @('tag', '--points-at', $head, '--list', 'v1.0.0-rc.*'))
    if ($tags.Count -ne 1) { throw 'The current commit must have exactly one v1.0.0 release candidate tag.' }
    $tag = $tags[0]

    $found = & gh repo view $repo --json nameWithOwner,visibility
    if ($LASTEXITCODE -ne 0) {
        if (-not $PSCmdlet.ShouldProcess($repo, 'Create private repository')) { return }
        Invoke-Checked 'gh' @('repo', 'create', $repo, '--private') | Out-Host
        $found = Invoke-Checked 'gh' @('repo', 'view', $repo, '--json', 'nameWithOwner,visibility')
    }
    $details = $found | ConvertFrom-Json
    if ($details.nameWithOwner -cne $repo -or $details.visibility -cne 'PRIVATE') {
        throw 'The repository must be private and owned by ror0torero.'
    }
    if (-not $PSCmdlet.ShouldProcess($repo, "Push main and $tag")) { return }
    Invoke-Checked 'git' @('-c','credential.helper=', '-c','credential.helper=!gh auth git-credential',
        'push','--atomic',$url,'refs/heads/main', "refs/tags/$tag") | Out-Host
    $remote = Invoke-Checked 'git' @('-c','credential.helper=', '-c','credential.helper=!gh auth git-credential',
        'ls-remote',$url,'refs/heads/main')
    if ($remote -notlike "$head*") { throw 'The verified remote branch does not match the local commit.' }
    if (-not $WaitForCI) {
        Invoke-Checked 'gh' @('run','list','--repo',$repo,'--commit',$head,'--workflow','Validate','--limit','3')
        return
    }
    for ($attempt = 0; $attempt -lt 12; $attempt++) {
        $runUrl = & gh @('run','list','--repo',$repo,'--commit',$head,'--workflow','Validate',
            '--event','push','--limit','1','--json','url','--jq','.[0].url // empty')
        if ($LASTEXITCODE -eq 0 -and $runUrl -match '/actions/runs/([0-9]+)$') {
            Invoke-Checked 'gh' @('run','watch',$Matches[1],'--repo',$repo,'--exit-status')
            return
        }
        Start-Sleep -Seconds 5
    }
    throw 'The push was verified. The hosted Validate run has not appeared yet.'
}
finally {
    Pop-Location
}
