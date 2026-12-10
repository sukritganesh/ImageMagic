param([switch]$AllModels, [switch]$Klein9B, [switch]$ZImageTurbo, [switch]$WanVideo)

$ErrorActionPreference = 'Stop'
$runtime = Join-Path $PSScriptRoot 'ComfyUI_windows_portable'
$cache = Join-Path $PSScriptRoot '.downloads'
$null = New-Item -ItemType Directory -Force $cache

function Get-Sha256([string]$Path) {
    $algorithm = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($Path)
    try {
        return [BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-', '')
    } finally {
        $stream.Dispose()
        $algorithm.Dispose()
    }
}

function Get-VerifiedFile([string]$Uri, [string]$Path, [string]$Digest) {
    if (Test-Path -LiteralPath $Path) {
        if ((Get-Sha256 $Path) -ne $Digest) {
            throw "Unexpected checksum for $Path. Move the file aside and rerun setup."
        }
        return
    }
    $null = New-Item -ItemType Directory -Force (Split-Path $Path)
    $part = "$Path.part"
    Write-Host "Downloading $(Split-Path $Path -Leaf)"
    if (!(Test-Path -LiteralPath $part) -or (Get-Sha256 $part) -ne $Digest) {
        & curl.exe --fail --location --retry 3 --continue-at - --output $part $Uri
        if ($LASTEXITCODE -ne 0) { throw 'Download interrupted. Rerun setup to resume.' }
        if ((Get-Sha256 $part) -ne $Digest) {
            throw "Checksum mismatch. Remove $part and rerun setup."
        }
    }
    Move-Item -LiteralPath $part -Destination $Path
}

$lock = [IO.File]::Open((Join-Path $cache 'setup.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
try {
    if (!(Test-Path -LiteralPath $runtime)) {
        $archive = Join-Path $cache 'ComfyUI-v0.46.0-nvidia.7z'
        Get-VerifiedFile 'https://github.com/Comfy-Org/ComfyUI/releases/download/v0.46.0/ComfyUI_windows_portable_nvidia.7z' $archive '6a5255c7ec01fdc54bdbd8e4507073cf6acda2fbeea74ae1829a50681af5fac6'
        & tar.exe -xf $archive -C $cache
        if ($LASTEXITCODE -ne 0) { throw 'Could not extract the NVIDIA runtime.' }
        $extracted = (Resolve-Path -LiteralPath (Join-Path $cache 'ComfyUI_windows_portable')).Path
        if ((Split-Path $extracted) -ne $cache -or (Split-Path $runtime) -ne $PSScriptRoot) {
            throw 'Unexpected runtime installation directory.'
        }
        Move-Item -LiteralPath $extracted -Destination $runtime
    }
    if (!(Test-Path -LiteralPath "$runtime/python_embeded/python.exe") -or !(Test-Path -LiteralPath "$runtime/ComfyUI/main.py")) {
        throw "Incomplete portable installation at $runtime. Move it aside before retrying."
    }
    $models = Join-Path $runtime 'ComfyUI/models'
    $files = Get-Content -Raw (Join-Path $PSScriptRoot 'models.json') | ConvertFrom-Json
    $groups = @('default')
    if ($AllModels) { $groups += 'all' }
    if ($ZImageTurbo) { $groups += 'z-image-turbo' }
    if ($WanVideo) { $groups += 'wan-video' }
    if ($Klein9B) { $groups += 'klein9b' }
    foreach ($file in $files) {
        if ($groups -contains $file.group -and !$file.gated) {
            Get-VerifiedFile $file.url (Join-Path $models $file.path) $file.sha256
        }
    }
    if ($Klein9B) {
        $gated = $files | Where-Object gated
        $checkpoint = Split-Path $gated.path -Leaf
        $destination = Join-Path "$models/diffusion_models" $checkpoint
        $candidate = $destination
        if (!(Test-Path -LiteralPath $destination)) {
            $staging = Join-Path $cache 'klein-9b'
            $candidate = Join-Path $staging $checkpoint
            if (!(Test-Path -LiteralPath $candidate)) {
                $url = [Uri]$gated.url
                $repo = $url.Segments[1] + $url.Segments[2].TrimEnd('/')
                $revision = $url.Segments[4].TrimEnd('/')
                Write-Host "Downloading $checkpoint from the approved Hugging Face account"
                $download = @'
import sys
from getpass import getpass
from huggingface_hub import get_token, hf_hub_download

repo, filename, revision, folder = sys.argv[1:]
token = get_token()
if not token and sys.stdin.isatty():
    token = getpass('Hugging Face read token for this download (hidden): ').strip()
if not token:
    sys.exit('A Hugging Face read token or a manually downloaded checkpoint is required.')
hf_hub_download(repo, filename, revision=revision, local_dir=folder, token=token)
'@
                & "$runtime/python_embeded/python.exe" -s -c $download $repo $checkpoint $revision $staging
                if ($LASTEXITCODE -ne 0) {
                    throw "Could not download Klein 9B. Check your Hugging Face model access and local login, or place the checkpoint at $destination and rerun setup."
                }
            }
        }
        if ((Get-Sha256 $candidate) -ne $gated.sha256) {
            throw "Unexpected checksum for $candidate. Move the file aside and rerun setup."
        }
        if ($candidate -ne $destination) { Move-Item -LiteralPath $candidate -Destination $destination }
    }
    Write-Host 'Setup complete. ImageMagic is ready to open.'
} finally {
    $lock.Dispose()
}
