param(
    [Parameter(Mandatory = $true)]
    [string]$ServiceName
)

$service = Get-Service -Name $ServiceName -ErrorAction Stop

if ($service.Status -ne "Running")
{
    Start-Service -Name $ServiceName -ErrorAction Stop
    Write-Output "$ServiceName has been created."
}
