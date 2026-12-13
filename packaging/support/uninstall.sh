#!/bin/bash
# Remove only this package's idle queues and known files. Never removes other HP drivers.
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export LC_ALL=C
DIR=/Library/Printers/HPHostBasedArm64
FILTER="$DIR/rastertohp"
MAP="$DIR/model-map.tsv"
PPDS=/Library/Printers/PPDs/Contents/Resources
if [ "$(id -u)" != 0 ]; then exec /usr/bin/sudo /bin/bash "$0" "$@"; fi
[ -r "$MAP" ] || { echo 'Driver model map is missing; no files were removed.' >&2; exit 1; }
owned_ppd() {
    /usr/bin/awk -v filter="$FILTER" '/^\*cupsFilter(2)?:/ {
        line=$0; sub(/^[^"]*"/, "", line); sub(/"[ \t\r]*$/, "", line)
        sub(/[ \t\r]+$/, "", line); n=split(line, field, /[ \t]+/)
        if (field[n] == filter) found=1
    } END {exit !found}' "$1"
}
queues=()
for path in /etc/cups/ppd/*.ppd; do
    [ -f "$path" ] || continue
    owned_ppd "$path" || continue
    queue=$(/usr/bin/basename "$path" .ppd)
    case "$queue" in
        HP_ARM64_*) ;;
        *) echo "Queue $queue uses this driver. Remove that manually named queue in System Settings before uninstalling." >&2; exit 1 ;;
    esac
    pending=$(/usr/bin/lpstat -W not-completed -o "$queue") || { echo "Cannot inspect jobs in $queue; nothing was removed." >&2; exit 1; }
    [ -z "$pending" ] || { echo "Finish or cancel jobs in $queue before uninstalling; nothing was removed." >&2; exit 1; }
    queues+=("$queue")
done
if [ "${#queues[@]}" -gt 0 ]; then
    for queue in "${queues[@]}"; do /usr/sbin/lpadmin -x "$queue"; done
fi
# Avoid breaking a queue created concurrently while the initial scan was running.
for path in /etc/cups/ppd/*.ppd; do
    [ -f "$path" ] || continue
    if owned_ppd "$path"; then
        echo 'A queue still uses this driver; driver files were retained. Remove it and retry.' >&2
        exit 1
    fi
done
while IFS=$'\t' read -r model ppd network; do
    [[ "$ppd" =~ ^HP-P[0-9]+w?-ARM64\.ppd\.gz$ ]] || { echo 'Invalid model map; driver files retained.' >&2; exit 1; }
    if [ -f "$PPDS/$ppd" ]; then
        if /usr/bin/gunzip -c "$PPDS/$ppd" | /usr/bin/awk -v filter="$FILTER" '/^\*cupsFilter(2)?:/ {
            line=$0; sub(/^[^"]*"/, "", line); sub(/"[ \t\r]*$/, "", line)
            sub(/[ \t\r]+$/, "", line); n=split(line, field, /[ \t]+/)
            if (field[n] == filter) found=1
        } END {exit !found}'; then
            /bin/rm -f "$PPDS/$ppd"
        else
            echo "Registered PPD $ppd now belongs to another driver; it was retained."
        fi
    fi
    /bin/rm -f "$DIR/ppds/$ppd"
done < "$MAP"
for name in rastertohp printer.icns model-map.tsv README.txt LICENSE setup-status.txt configure-printer.sh diagnose.sh uninstall.sh; do
    /bin/rm -f "$DIR/$name"
done
/bin/rmdir "$DIR/ppds" 2>/dev/null || true
if ! /bin/rmdir "$DIR" 2>/dev/null; then
    echo "Additional files in $DIR were retained."
fi
/usr/sbin/pkgutil --forget local.hp.p1100.arm64 >/dev/null 2>&1 || true
echo 'HP P1100 ARM64 driver removed. Other printer drivers and queues were preserved.'
