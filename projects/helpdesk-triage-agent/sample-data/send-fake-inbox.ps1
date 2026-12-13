# Sends the 30 fake emails in fake-inbox.csv to Mailpit (localhost:1025).
# All senders, hosts and links are fake (example.* domains). Nothing leaves your machine.
$emails = Import-Csv "$PSScriptRoot\fake-inbox.csv"
foreach ($e in $emails) {
    Send-MailMessage -SmtpServer "localhost" -Port 1025 `
        -From $e.from -To "helpdesk@example.com" `
        -Subject $e.subject -Body $e.body -WarningAction SilentlyContinue
    Write-Host "Sent $($e.id): $($e.subject)"
    Start-Sleep -Milliseconds 200
}
Write-Host "Done. Open http://localhost:8025 to see the inbox."