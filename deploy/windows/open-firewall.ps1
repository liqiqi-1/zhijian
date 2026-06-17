$ErrorActionPreference = "Stop"

$rules = @(
    @{ Name = "Zhijian API HTTP"; Port = 80 },
    @{ Name = "Zhijian API HTTPS"; Port = 443 }
)

foreach ($rule in $rules) {
    $existing = Get-NetFirewallRule -DisplayName $rule.Name -ErrorAction SilentlyContinue
    if (-not $existing) {
        New-NetFirewallRule -DisplayName $rule.Name -Direction Inbound -Protocol TCP -LocalPort $rule.Port -Action Allow | Out-Null
    }
}

Write-Host "Windows Firewall allows inbound TCP 80 and 443."
