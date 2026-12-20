# Local, receive-only capture. Use only an already installed, compatible adapter.
param([Parameter(Mandatory)][ValidatePattern('^COM\d+$')][string]$Port,
      [ValidateRange(1,7200)][int]$Seconds=300,
      [string]$OutputPath=(Join-Path $PWD ("uart-"+(Get-Date -Format yyyyMMdd-HHmmss)+".log")))
$ErrorActionPreference='Stop'
$uart=[System.IO.Ports.SerialPort]::new($Port,115200,'None',8,'One')
$uart.DtrEnable=$false
$uart.RtsEnable=$false
$uart.ReadBufferSize=131072
$stream=$null
try {
    $stream=[IO.File]::Open($OutputPath,'CreateNew','Write','Read')
    $uart.Open()
    Write-Host "Recording locally for $Seconds seconds. Treat the file as private."
    $timer=[Diagnostics.Stopwatch]::StartNew()
    $buffer=[byte[]]::new(8192)
    while($timer.Elapsed.TotalSeconds -lt $Seconds) {
        $n=[Math]::Min($uart.BytesToRead,$buffer.Length)
        if ($n -gt 0) {
            $read=$uart.Read($buffer,0,$n)
            $stream.Write($buffer,0,$read)
            $stream.Flush()
        } else { Start-Sleep -Milliseconds 25 }
    }
} finally {
    if ($stream) { $stream.Dispose() }
    $uart.Dispose()
}
