param(
    [string]$MpfHost = "127.0.0.1",
    [int]$ServicePort = 5051,
    [int]$DurationSeconds = 2,
    [int]$TimeoutSeconds = 5
)

$ErrorActionPreference = "Stop"
$lampNames = @(
    "l_right_ramp1",
    "l_right_ramp2",
    "l_left_ramp1",
    "l_left_ramp2",
    "l_right_ramp2a",
    "l_right_ramp2b"
)

function Convert-BcpLine {
    param([string]$Line)

    $command = $Line
    $arguments = @{}

    if ($Line.Contains("?")) {
        $parts = $Line.Split("?", 2)
        $command = $parts[0]
        $query = $parts[1]

        if ($query.StartsWith("json=")) {
            $json = $query.Substring(5)
            $arguments = $json | ConvertFrom-Json
        }
        else {
            foreach ($chunk in $query.Split("&")) {
                if (-not $chunk) {
                    continue
                }
                $keyValue = $chunk.Split("=", 2)
                $key = [uri]::UnescapeDataString($keyValue[0])
                $value = [uri]::UnescapeDataString($keyValue[1])

                if ($value.StartsWith("bool:", [System.StringComparison]::OrdinalIgnoreCase)) {
                    $value = [bool]::Parse($value.Substring(5))
                }
                elseif ($value.StartsWith("int:", [System.StringComparison]::OrdinalIgnoreCase)) {
                    $value = [int]$value.Substring(4)
                }
                elseif ($value.StartsWith("float:", [System.StringComparison]::OrdinalIgnoreCase)) {
                    $value = [double]$value.Substring(6)
                }
                elseif ($value -eq "NoneType:") {
                    $value = $null
                }

                $arguments[$key] = $value
            }
        }
    }

    return [PSCustomObject]@{
        Command = $command
        Arguments = $arguments
    }
}

$tcpClient = $null
$networkStream = $null

function Send-BcpCommand {
    param(
        [Parameter(Mandatory)]
        [string]$Command,
        [Parameter(Mandatory)]
        [System.Collections.IDictionary]$Arguments
    )

    $queryParts = New-Object System.Collections.Generic.List[string]

    foreach ($key in $Arguments.Keys) {
        $value = [string]$Arguments[$key]
        $encodedKey = [uri]::EscapeDataString([string]$key)
        $encodedValue = [uri]::EscapeDataString($value)
        $queryParts.Add("$encodedKey=$encodedValue")
    }

    $line = "$Command?$($queryParts -join '&')"
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($line + "`n")
    $networkStream.Write($bytes, 0, $bytes.Length)
    $networkStream.Flush()
}

function Read-BcpLine {
    param([int]$TimeoutMilliseconds)

    $deadline = [Environment]::TickCount64 + $TimeoutMilliseconds
    $lineBytes = New-Object System.Collections.Generic.List[byte]
    $networkStream.ReadTimeout = $TimeoutMilliseconds

    while ([Environment]::TickCount64 -lt $deadline) {
        try {
            $value = $networkStream.ReadByte()
        }
        catch [System.IO.IOException] {
            return $null
        }
        if ($value -lt 0) {
            break
        }
        if ($value -eq 10) {
            break
        }
        if ($value -ne 13) {
            $lineBytes.Add([byte]$value)
        }
    }

    if ($lineBytes.Count -eq 0) {
        return $null
    }

    return [System.Text.Encoding]::UTF8.GetString($lineBytes.ToArray())
}

function Wait-BcpResponse {
    param(
        [Parameter(Mandatory)]
        [string]$ExpectedCommand,
        [int]$TimeoutMilliseconds
    )

    $deadline = [Environment]::TickCount64 + $TimeoutMilliseconds

    while ([Environment]::TickCount64 -lt $deadline) {
        $line = Read-BcpLine -TimeoutMilliseconds (
            [Math]::Max(1, [int]($deadline - [Environment]::TickCount64))
        )
        if (-not $line) {
            continue
        }

        $response = Convert-BcpLine -Line $line
        if ($response.Command -eq $ExpectedCommand) {
            return $response
        }
    }

    throw "Temps depasse en attendant la reponse MPF '$ExpectedCommand'."
}

try {
    Write-Host "Connexion au service MPF sur ${MpfHost}:${ServicePort}..." -ForegroundColor Cyan
    $tcpClient = [System.Net.Sockets.TcpClient]::new()
    $tcpClient.ReceiveTimeout = $TimeoutSeconds * 1000
    $tcpClient.SendTimeout = $TimeoutSeconds * 1000
    $connectAsync = $tcpClient.BeginConnect($MpfHost, $ServicePort, $null, $null)
    if (-not $connectAsync.AsyncWaitHandle.WaitOne($TimeoutSeconds * 1000, $false)) {
        $tcpClient.Close()
        throw "Connexion TCP au service MPF impossible avant $TimeoutSeconds secondes."
    }
    $tcpClient.EndConnect($connectAsync)
    $networkStream = $tcpClient.GetStream()
    Write-Host "TCP etabli avec le service MPF." -ForegroundColor Green

    Send-BcpCommand -Command "service" -Arguments @{
        subcommand = "start"
    }
    Write-Host "Commande MPF envoyee: service start" -ForegroundColor Cyan
    Start-Sleep -Milliseconds 300

    Send-BcpCommand -Command "service" -Arguments @{
        subcommand = "list_lights"
    }
    Write-Host "Commande MPF envoyee: service list_lights" -ForegroundColor Cyan
    $listResponse = Wait-BcpResponse -ExpectedCommand "list_lights" -TimeoutMilliseconds (
        $TimeoutSeconds * 1000
    )
    Write-Host "Reponse MPF recue: list_lights" -ForegroundColor Green

    $recognizedLights = @()
    $lightEntries = $listResponse.Arguments.lights

    if ($null -eq $lightEntries) {
        throw "La reponse list_lights ne contient aucune liste de lampes."
    }

    foreach ($entry in $lightEntries) {
        if ($entry -is [System.Array]) {
            if ($entry.Count -ge 3) {
                $recognizedLights += [string]$entry[2]
            }
        }
        elseif ($entry -is [System.Management.Automation.PSObject] -and $entry.name) {
            $recognizedLights += [string]$entry.name
        }
        elseif ($entry -is [string]) {
            $recognizedLights += $entry
        }
    }

    foreach ($lampName in $lampNames) {
        if ($recognizedLights -notcontains $lampName) {
            throw "Lampe '$lampName' absente de la reponse MPF list_lights."
        }
        Write-Host "OK: Lampe reconnue - $lampName" -ForegroundColor Green
    }

    Write-Host ""
    Write-Host "Debut du test visuel des lampes." -ForegroundColor Cyan

    foreach ($lampName in $lampNames) {
        Write-Host ""
        Write-Host "Test en cours: $lampName" -ForegroundColor Yellow

        Send-BcpCommand -Command "service" -Arguments @{
            subcommand = "light_color"
            light = $lampName
            color = "red"
        }
        $colorResponse = Wait-BcpResponse -ExpectedCommand "light_color" -TimeoutMilliseconds (
            $TimeoutSeconds * 1000
        )

        if ($colorResponse.Arguments.error -and $colorResponse.Arguments.error -ne $false) {
            throw "MPF a refuse l'allumage de '$lampName': $($colorResponse.Arguments.error)"
        }

        Write-Host "  Allumee en rouge pendant $DurationSeconds secondes." -ForegroundColor Green
        Start-Sleep -Seconds $DurationSeconds

        Send-BcpCommand -Command "service" -Arguments @{
            subcommand = "light_color"
            light = $lampName
            color = "off"
        }
        $offResponse = Wait-BcpResponse -ExpectedCommand "light_color" -TimeoutMilliseconds (
            $TimeoutSeconds * 1000
        )

        if ($offResponse.Arguments.error -and $offResponse.Arguments.error -ne $false) {
            throw "MPF a refuse l'extinction de '$lampName': $($offResponse.Arguments.error)"
        }

        Write-Host "  Eteinte: OK" -ForegroundColor Green
    }

    Write-Host ""
    Write-Host "Extinction finale des six lampes..." -ForegroundColor Cyan

    foreach ($lampName in $lampNames) {
        Send-BcpCommand -Command "service" -Arguments @{
            subcommand = "light_color"
            light = $lampName
            color = "off"
        }
        $offResponse = Wait-BcpResponse -ExpectedCommand "light_color" -TimeoutMilliseconds (
            $TimeoutSeconds * 1000
        )

        if ($offResponse.Arguments.error -and $offResponse.Arguments.error -ne $false) {
            throw "MPF a refuse l'extinction finale de '$lampName': $($offResponse.Arguments.error)"
        }
        Write-Host "  $lampName eteinte" -ForegroundColor Green
    }

    Send-BcpCommand -Command "service" -Arguments @{
        subcommand = "stop"
    }
    Wait-BcpResponse -ExpectedCommand "service_stop" -TimeoutMilliseconds (
        $TimeoutSeconds * 1000
    ) | Out-Null

    Write-Host ""
    Write-Host "Test termine: toutes les lampes ont ete traitees." -ForegroundColor Green
}
catch {
    Write-Host ""
    Write-Host "ERREUR: $($_.Exception.Message)" -ForegroundColor Red

    if ($networkStream) {
        foreach ($lampName in $lampNames) {
            try {
                Send-BcpCommand -Command "service" -Arguments @{
                    subcommand = "light_color"
                    light = $lampName
                    color = "off"
                }
                Start-Sleep -Milliseconds 30
            }
            catch {
            }
        }

        try {
            Send-BcpCommand -Command "service" -Arguments @{
                subcommand = "stop"
            }
        }
        catch {
        }
    }

    exit 1
}
finally {
    if ($networkStream) {
        $networkStream.Close()
        $networkStream.Dispose()
    }
    if ($tcpClient) {
        $tcpClient.Close()
        $tcpClient.Dispose()
    }
}
