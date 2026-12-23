$ErrorActionPreference = 'Stop'
$targetRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path
if ((Get-Item -LiteralPath $targetRoot -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Refusing a linked workbench root.' }
if ((Split-Path -Leaf $targetRoot) -ne 'branch-review-workbench') { throw 'Unexpected workbench directory.' }
$marker = Join-Path $targetRoot '.workbench-owner'
if ((Get-Content -LiteralPath $marker -Raw).Trim() -ne 'videoclip-branch-review-workbench-v1') { throw 'Ownership marker mismatch.' }
if (Get-ChildItem -LiteralPath $targetRoot -Force -Recurse | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) { throw 'Refusing to follow links in workbench directory.' }
$resolvedTarget = [IO.Path]::GetFullPath($targetRoot)
if ($resolvedTarget -ne $targetRoot -or $targetRoot.Length -lt 20) { throw 'Unsafe target path.' }
Remove-Item -LiteralPath $targetRoot -Recurse -Force
Write-Output 'Review workbench removed. Product files and original evidence were preserved.'
