[CmdletBinding(SupportsShouldProcess)]
param()

$ErrorActionPreference = 'Stop'
$repo = 'ror0torero/air-quality-forecasting-monitoring-pipeline'
$url = "https://github.com/$repo.git"
$tag = 'v1.0.0-rc.2'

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
    $candidate = Invoke-Checked 'git' @('rev-list', '-n', '1', $tag)
    if ($head -cne $candidate) { throw "$tag must point to the current commit on main." }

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
    Invoke-Checked 'gh' @('run','list','--repo',$repo,'--commit',$head,'--workflow','Validate','--limit','3')
}
finally {
    Pop-Location
}
