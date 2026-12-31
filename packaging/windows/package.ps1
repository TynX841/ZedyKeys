$ErrorActionPreference = 'Stop'
$version = (Get-Content packaging/deb/DEBIAN/control | Where-Object { $_ -match '^Version:' }).Split(' ')[1]
$payload = (Resolve-Path payload).Path
$out = (New-Item -ItemType Directory -Force release).FullName
$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (!(Test-Path $iscc)) {
    choco install innosetup --yes --no-progress
    if ($LASTEXITCODE) { throw 'Inno Setup unavailable' }
}
if ((Get-Content "$payload\_internal\src\zedykeys\version.txt" -Raw).Trim() -ne $version) { throw 'Version mismatch' }
if (!(Test-Path "$payload\ZedyKeys.exe")) { throw 'Missing executable' }
if ((Get-Item "$payload\ZedyKeys.exe").VersionInfo.ProductVersion -ne $version) { throw 'Executable version mismatch' }
& $iscc "/DVersion=$version" "/DPayload=$payload" "/O$out" packaging/windows/installer.iss
if ($LASTEXITCODE) { throw 'Installer compilation failed' }
$dest = "$env:RUNNER_TEMP\ZedyKeysTest"
function Verify-Process($file, $params) {
    $proc = Start-Process -FilePath $file -ArgumentList $params -Wait -PassThru
    if ($proc.ExitCode -ne 0) { throw "$file failed with exit code $($proc.ExitCode)" }
}
Verify-Process "$out\ZedyKeys-$version-Windows-x64-Setup.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=`"$dest`""
$env:QT_QPA_PLATFORM = 'offscreen'
Verify-Process "$dest\ZedyKeys.exe" '--self-test'
Verify-Process "$dest\unins000.exe" '/VERYSILENT /NORESTART'
