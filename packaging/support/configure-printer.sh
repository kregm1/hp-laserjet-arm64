#!/bin/bash
# Configure only queues owned by this package. Requires only macOS system tools.
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export LC_ALL=C
DIR=/Library/Printers/HPHostBasedArm64
MAP="$DIR/model-map.tsv"
FILTER="$DIR/rastertohp"
TMPPPD=""
cleanup() { if [ -n "$TMPPPD" ]; then /bin/rm -f "$TMPPPD"; fi; }
trap cleanup EXIT

usage() {
    cat <<'EOF'
Usage:
  configure-printer.sh                            add all supported USB printers
  configure-printer.sh --model P1109w              add that model over USB
  configure-printer.sh --model P1109w --uri 'socket://printer.local:9100'
  configure-printer.sh --uri 'usb://HP/...P1102?serial=...'
  configure-printer.sh --list-models
  configure-printer.sh --dry-run --model P1109w --uri 'socket://192.0.2.10:9100'

Network setup uses an existing printer network connection, not Wi-Fi provisioning.
Only the selected model's entry is used; other/default printers are unchanged.
EOF
}
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
model=""; uri=""; dry_run=0; list_models=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        --model) [ "$#" -ge 2 ] || fail '--model needs a model'; [ -z "$model" ] || fail 'duplicate --model'; model=$2; shift 2 ;;
        --uri) [ "$#" -ge 2 ] || fail '--uri needs an address'; [ -z "$uri" ] || fail 'duplicate --uri'; uri=$2; shift 2 ;;
        --dry-run) dry_run=1; shift ;;
        --list-models) list_models=1; shift ;;
        --help|-h) usage; exit 0 ;;
        *) usage >&2; fail "unknown argument: $1" ;;
    esac
done
if [ -n "${HP_ARM64_DRY_RUN_DIR:-}" ]; then
    [ "$dry_run" = 1 ] || [ "$list_models" = 1 ] || fail 'HP_ARM64_DRY_RUN_DIR is allowed only with --dry-run or --list-models'
    DIR=$HP_ARM64_DRY_RUN_DIR
    MAP="$DIR/model-map.tsv"
fi
[ -r "$MAP" ] || fail "install the driver package first ($MAP is missing)"
if [ "$list_models" = 1 ]; then
    [ -z "$uri$model" ] && [ "$dry_run" = 0 ] || fail '--list-models cannot be combined with setup options'
    /usr/bin/awk -F '\t' '{printf "%s\tUSB%s\n", $1, ($3 == "1" ? ", socket://host:9100" : "")}' "$MAP"
    exit 0
fi

# All model/filename/transport choices come from the build-time registry.
lookup_model() {
    local requested=$1 record
    [[ "$requested" =~ ^[Pp][0-9]+[Ww]?$ ]] || return 1
    record=$(/usr/bin/awk -F '\t' -v wanted="$requested" 'tolower($1)==tolower(wanted) {print; count++} END {if (count != 1) exit 1}' "$MAP") || return 1
    IFS=$'\t' read -r canonical ppd network <<< "$record"
    [[ "$canonical" =~ ^P[0-9]+w?$ ]] || return 1
    [[ "$ppd" =~ ^HP-P[0-9]+w?-ARM64\.ppd\.gz$ ]] || return 1
    [ "$network" = 0 ] || [ "$network" = 1 ] || return 1
}
if [ -n "$model" ]; then
    lookup_model "$model" || fail "unsupported model: $model (use --list-models)"
    model=$canonical
fi

safe_uri_characters() {
    [ "${#1}" -le 4096 ] || return 1
    if [[ "$1" =~ [[:cntrl:][:space:]] ]]; then return 1; fi
    # Encoded USB serials are fine; shell metacharacters, credentials and controls
    # are not accepted. No URI is ever evaluated as shell code.
    printf '%s\n' "$1" | /usr/bin/grep -Eq '^[][A-Za-z0-9._~:/?&=+%,-]+$' || return 1
    /usr/bin/awk -v uri="$1" 'BEGIN {
        while (match(uri, /%/)) {
            code=substr(uri, RSTART+1, 2)
            if (code !~ /^[0-9a-fA-F][0-9a-fA-F]$/ || code ~ /^(0[0-9a-fA-F]|1[0-9a-fA-F]|7[fF])$/) exit 1
            uri=substr(uri, RSTART+3)
        }
    }'
}
usb_model() {
    local value=$1 candidate
    safe_uri_characters "$value" || return 1
    candidate=$(/usr/bin/awk -v uri="$value" 'BEGIN {
        uri=tolower(uri)
        if (uri !~ /^usb:\/\/(hp|hewlett-packard)\//) exit 1
        sub(/^usb:\/\/[^\/]*\//, "", uri)
        sub(/\?.*$/, "", uri)
        gsub(/%20/, " ", uri)
        # HP ships this additional P1102w product spelling in its own PPD.
        sub(/p 1102w$/, "p1102w", uri)
        if (uri !~ /^(hp )?laserjet professional p[0-9]+w?$/) exit 1
        sub(/^(hp )?laserjet professional /, "", uri)
        print uri
    }') || return 1
    lookup_model "$candidate" || return 1
    printf '%s\n' "$canonical"
}
validated_uri=""
valid_hostname_or_ipv4() {
    /usr/bin/awk -v host="$1" 'BEGIN {
        if (length(host) > 253) exit 1
        n=split(host, label, /\./)
        for (i=1; i<=n; i++) {
            if (length(label[i]) < 1 || length(label[i]) > 63 || label[i] !~ /^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?$/) exit 1
        }
        if (host ~ /^[0-9.]+$/) {
            if (n != 4) exit 1
            for (i=1; i<=4; i++) if (label[i]+0 > 255) exit 1
        }
    }'
}
valid_ipv6() {
    /usr/bin/awk -v address="$1" 'BEGIN {
        if (address !~ /:/ || address ~ /:::/) exit 1
        tmp=address; compressed=gsub(/::/, "X", tmp)
        if (compressed > 1) exit 1
        n=split(address, part, /:/); count=0
        for (i=1; i<=n; i++) {
            if (part[i] == "") continue
            if (length(part[i]) > 4 || part[i] !~ /^[0-9A-Fa-f]+$/) exit 1
            count++
        }
        if (compressed == 1) {if (count >= 8) exit 1}
        else if (count != 8 || address ~ /^:/ || address ~ /:$/) exit 1
    }'
}
validate_uri() {
    local wanted=$1 value=$2 detected host
    lookup_model "$wanted" || return 1
    safe_uri_characters "$value" || return 1
    case "$value" in
        usb://*)
            detected=$(usb_model "$value") || return 1
            [ "$detected" = "$wanted" ] || return 1
            validated_uri=$value
            ;;
        socket://*)
            [ "$network" = 1 ] || return 1
            # Raw JetDirect only: no userinfo, path, query, fragments or other ports.
            if [[ "$value" =~ ^socket://([A-Za-z0-9][A-Za-z0-9.-]*|\[[0-9A-Fa-f:]+\]):9100$ ]]; then
                host=${value#socket://}; host=${host%:9100}
                case "$host" in
                    \[*\]) host=${host#\[}; host=${host%\]}; valid_ipv6 "$host" || return 1 ;;
                    *) valid_hostname_or_ipv4 "$host" || return 1 ;;
                esac
                validated_uri=$(printf '%s' "$value" | /usr/bin/tr '[:upper:]' '[:lower:]')
            else
                return 1
            fi
            ;;
        *) return 1 ;;
    esac
}
owned_ppd() {
    /usr/bin/awk -v filter="$FILTER" '/^\*cupsFilter(2)?:/ {
        line=$0; sub(/^[^"]*"/, "", line); sub(/"[ \t\r]*$/, "", line)
        sub(/[ \t\r]+$/, "", line); n=split(line, field, /[ \t]+/)
        if (field[n] == filter) found=1
    } END {exit !found}' "$1"
}
configure_one() {
    local selected=$1 device=$2 digest queue existing pending existing_uri
    validate_uri "$selected" "$device" || fail "address does not match supported model $selected"
    device=$validated_uri
    digest=$(printf '%s' "$device" | /usr/bin/shasum -a 256 | /usr/bin/awk '{print substr($1,1,12)}')
    queue="HP_ARM64_${selected}_${digest}"
    if [ "$dry_run" = 1 ]; then
        printf 'MODEL=%s\nPPD=%s\nURI=%s\nQUEUE=%s\n' "$selected" "$ppd" "$device" "$queue"
        return 0
    fi
    [ -x "$FILTER" ] && [ -r "$DIR/ppds/$ppd" ] || fail "installed driver files for $selected are incomplete"
    existing="/etc/cups/ppd/$queue.ppd"
    if [ -e "$existing" ] || /usr/bin/lpstat -p "$queue" >/dev/null 2>&1; then
        [ -f "$existing" ] && owned_ppd "$existing" || fail "queue name $queue belongs to another driver; it was not changed"
        existing_uri=$(/usr/bin/lpstat -v "$queue" | /usr/bin/awk -v q="$queue" '$1=="device" && $2=="for" && $3==q":" {sub(/^[^:]*: /, ""); print}') || fail "cannot inspect address of $queue"
        [ "$existing_uri" = "$device" ] || fail "queue $queue points to another device; it was not changed"
        pending=$(/usr/bin/lpstat -W not-completed -o "$queue") || fail "cannot inspect pending jobs for $queue"
        [ -z "$pending" ] || fail "finish or cancel pending jobs in $queue before changing it"
    fi
    TMPPPD=$(/usr/bin/mktemp /private/tmp/hp-arm64-ppd.XXXXXX)
    /usr/bin/gunzip -c "$DIR/ppds/$ppd" > "$TMPPPD"
    /usr/sbin/lpadmin -p "$queue" -E -v "$device" -P "$TMPPPD" \
        -D "HP LaserJet $selected (Apple Silicon)" \
        -o PageSize=A4 -o PageRegion=A4 -o InputSlot=Auto \
        -o printer-error-policy=retry-job -o printer-is-shared=false
    /bin/rm -f "$TMPPPD"; TMPPPD=""
    printf 'Ready: HP LaserJet %s (Apple Silicon), queue %s\n' "$selected" "$queue"
}

if [ -n "$uri" ]; then
    if [ -z "$model" ]; then
        model=$(usb_model "$uri") || fail '--model is required for network setup; USB must be an exact supported HP model'
    fi
    validate_uri "$model" "$uri" || fail "invalid or mismatched address for $model"
    if [ "$dry_run" = 0 ] && [ "$(id -u)" != 0 ]; then
        exec /usr/bin/sudo /bin/bash "$0" --model "$model" --uri "$uri"
    fi
    configure_one "$model" "$uri"
    exit 0
fi
[ "$dry_run" = 0 ] || fail '--dry-run needs an explicit --uri and a model for network addresses'
if [ "$(id -u)" != 0 ]; then
    if [ -n "$model" ]; then
        exec /usr/bin/sudo /bin/bash "$0" --model "$model"
    else
        exec /usr/bin/sudo /bin/bash "$0"
    fi
fi
devices=$(/usr/sbin/lpinfo --include-schemes usb -v) || fail 'cannot enumerate USB printers; check the macOS print service'
found=0
while IFS= read -r candidate; do
    [ -n "$candidate" ] || continue
    detected=$(usb_model "$candidate") || continue
    if [ -n "$model" ] && [ "$detected" != "$model" ]; then continue; fi
    configure_one "$detected" "$candidate"
    found=$((found + 1))
done < <(printf '%s\n' "$devices" | /usr/bin/awk '$2 ~ /^usb:\/\// {print $2}' | /usr/bin/sort -u)
if [ "$found" = 0 ]; then
    echo 'Driver installed; no matching supported USB printer is currently connected.'
    echo 'Connect and power on the printer, then run Add Printers.command.'
    echo 'For a network w model use --model P1109w --uri socket://HOST:9100.'
    exit 2
fi
