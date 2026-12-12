Get-ComputerInfo |
 Select-Object OsName

Get-Volume | Select-Object DriveLetter,
    @{Name="FreeGB"; Expression= {
        [math]::Round($_.SizeRemaining / 1GB, 2)
    }}

Get-Service WinRM |
 Select-Object Name, Status

Get-Process |
 Sort-Object WS -Descending |
 Select-Object -First 5 Name, Id,
    @{Name="MemoryMB"; Expression={
        [math]::Round($_.WS / 1MB, 2)
    }}

$rm_status = (Get-Service WinRM).Status

if ($rm_status -ne "Running")
{
    Write-Output "WinRM is not running!"
}
