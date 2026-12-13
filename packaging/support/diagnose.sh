#!/bin/bash
# Read-only diagnostics. Does not send print data, reset devices or change logging.
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
DIR=/Library/Printers/HPHostBasedArm64
printf '=== macOS / architecture ===\n'
/usr/bin/sw_vers
/usr/bin/uname -m
printf '\n=== Installed driver ===\n'
/usr/sbin/pkgutil --pkg-info local.hp.p1100.arm64 2>&1
/usr/bin/file "$DIR/rastertohp"
/usr/bin/codesign --verify --strict --verbose=2 "$DIR/rastertohp" 2>&1
printf '\n=== Supported models ===\n'
/bin/cat "$DIR/model-map.tsv" 2>/dev/null
printf '\n=== USB printers ===\n'
/usr/sbin/lpinfo --include-schemes usb -v 2>&1
printf '\n=== Print queues ===\n'
/usr/bin/lpstat -p -l 2>&1
/usr/bin/lpstat -W not-completed -o 2>&1
printf '\n=== Installer setup status ===\n'
/bin/cat "$DIR/setup-status.txt" 2>/dev/null || true
printf '\n=== Recent relevant CUPS errors ===\n'
if [ -r /var/log/cups/error_log ]; then
    /usr/bin/tail -n 250 /var/log/cups/error_log | /usr/bin/grep -Ei 'HP_ARM64|HPHostBasedArm64|rastertohp|filter failed|unable|error' | /usr/bin/tail -n 40
else
    echo 'The CUPS error log is absent or not readable by the current user.'
fi
echo 'Diagnostic output may contain USB serials, local IP addresses and usernames; review before sharing it.'
