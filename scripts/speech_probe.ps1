# Neutral speech timing probe (auto-routes ZH/EN Windows SAPI voices, supports pace="fast" and flags unsupported languages).
# Input is a JSON array of strings or {text, pace} objects encoded as UTF-8.
# SPDX-License-Identifier: MIT
# Provenance: mise-director v1.3.0 | Author: AuteurKit | Source: https://github.com/AuteurKit/mise-director
param([string]$VoiceName = "Microsoft Zira Desktop", [string]$ZhVoiceName = "Microsoft Huihui Desktop")
$ErrorActionPreference = "Stop"
[Console]::InputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$lines = [Console]::In.ReadToEnd() | ConvertFrom-Json
if ($null -eq $lines) { $lines = @() } elseif ($lines -is [string] -or $lines -is [pscustomobject]) { $lines = @($lines) }
if ($lines.Count -eq 0) { "[]"; exit 0 }

$voice = New-Object -ComObject SAPI.SpVoice
$allVoices = @($voice.GetVoices())

function Find-Voice([string]$Preferred, [string[]]$Patterns) {
    $hit = $allVoices | Where-Object { $_.GetDescription().StartsWith($Preferred) } | Select-Object -First 1
    if ($hit) { return $hit }
    foreach ($p in $Patterns) {
        if ($hit = $allVoices | Where-Object { $_.GetDescription() -match $p } | Select-Object -First 1) { return $hit }
    }
    return $null
}

function New-Unmeasured([string]$Reason, [string]$Pace) {
    [PSCustomObject]@{ raw = 0.0; active = $null; status = "unmeasured"; reason = $Reason; pace = $Pace }
}

$enVoice = Find-Voice $VoiceName @("English", "Zira", "David", "Mark")
$zhVoice = Find-Voice $ZhVoiceName @("Chinese", "Huihui", "Kangkang", "Yaoyao", "Xiaoxiao", "Hanhan", "Tracy")

$seconds = foreach ($item in $lines) {
    $isObj = $item -is [pscustomobject] -and $null -ne $item.PSObject.Properties["text"]
    $text = if ($isObj) { [string]$item.text } else { [string]$item }
    $pace = if ($isObj -and $item.PSObject.Properties["pace"] -and $item.pace) { [string]$item.pace } else { "normal" }
    $hasHan = [regex]::IsMatch($text, '[\u3400-\u9fff]')
    if (-not [regex]::IsMatch($text, '[\p{L}\p{Nd}]')) { New-Unmeasured "non_verbal_punctuation" $pace; continue }
    # Flag non-ZH/EN scripts (JP/KR/Cyrillic/Arabic/Thai or FR/DE/ES/PT/IT cues) instead of misreading with Zira
    $latAccents = if ($hasHan) { 0 } else { [regex]::Matches($text, '[\u00c0-\u024f\u1e00-\u1eff]').Count }
    $euWords = if ($hasHan) { 0 } else { [regex]::Matches($text, '(?i)(?<![\p{L}])(?:bonjour|bonsoir|merci|avec|vous|nous|dans|très|était|mais|cette|guten|danke|nicht|ich|und|aber|wie|geht|hola|gracias|pero|porque|buenos|estás|dónde|obrigado|não|você|ciao|grazie|perché|sono|questo)(?![\p{L}])').Count }
    if ([regex]::IsMatch($text, '[\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff\u0600-\u06ff\u0e00-\u0e7f¿¡ßœæ]') -or
        (-not $hasHan -and ($latAccents -ge 2 -or ($latAccents -ge 1 -and $euWords -ge 1) -or $euWords -ge 2))) {
        New-Unmeasured "unsupported_lang" $pace; continue
    }
    $chosen = if ($hasHan) { $zhVoice } else { $enVoice }
    if ($null -eq $chosen) { New-Unmeasured "missing_sapi_voice_$(if ($hasHan) { 'zh' } else { 'en' })" $pace; continue }
    $voice.Voice = $chosen
    $voice.Rate = if ($pace -eq "fast") { 2 } else { 0 }
    $stream = New-Object -ComObject SAPI.SpMemoryStream
    $stream.Format.Type = 22 # 22050 Hz, 16-bit mono
    $voice.AudioOutputStream = $stream
    $null = $voice.Speak($text, 16) # SVSFIsNotXML
    [byte[]]$pcm = $stream.GetData()
    $left = 0; $right = $pcm.Length - 2
    while ($left -lt $right -and [Math]::Abs([int][BitConverter]::ToInt16($pcm, $left)) -lt 328) { $left += 2 }
    while ($right -gt $left -and [Math]::Abs([int][BitConverter]::ToInt16($pcm, $right)) -lt 328) { $right -= 2 }
    if ($left -ge $right) { New-Unmeasured "empty_pcm" $pace; continue }
    $bps = $stream.Format.GetWaveFormatEx().AvgBytesPerSec
    [PSCustomObject]@{
        raw = [Math]::Round($pcm.Length / $bps, 3)
        active = [Math]::Round(($right - $left + 2) / $bps, 3)
        status = "ok"; pace = $pace; rate = $voice.Rate; voice = $chosen.GetDescription()
    }
}
ConvertTo-Json -InputObject @($seconds) -Compress
