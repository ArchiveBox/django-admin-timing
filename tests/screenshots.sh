#!/usr/bin/env bash
set -euo pipefail
url=$1
out=$2
mkdir -p "$out"
cat > bashrc <<'RC'
PS1='\[\e[1;36m\]admin \[\e[1;32m\]$\[\e[0m\] '
RC

capture() {
    local name=$1 args=$2
    # Capture the real terminal after curl has received every header.
    xterm -u8 +lc -fa 'DejaVu Sans Mono' -fs 11 -geometry 118x13 -b 20 \
        -fg '#e2e8f0' -bg '#101923' -xrm 'XTerm*color10: #75d8a6' \
        -xrm 'XTerm*color14: #63d7ed' -e script -qefc 'bash --rcfile bashrc -i' "$name.log" &
    local term=$! window
    window=$(xdotool search --sync --onlyvisible --pid "$term" | head -1)
    xdotool windowfocus "$window"
    xdotool type --delay 2 "curl -sS -D - -o /dev/null -b cookies $args"
    xdotool key Return
    until [[ $(grep -ac "admin " "$name.log") -eq 2 ]]; do
        kill -0 "$term"
        sleep 0.05
    done
    if [[ "$name" == plain ]]; then
        grep -aq '200 OK' "$name.log"
        if grep -aq 'Server-Timing:' "$name.log"; then exit 1; fi
    else
        grep -aq 'Server-Timing:' "$name.log"
    fi
    if grep -aiq 'Set-Cookie:' "$name.log"; then exit 1; fi
    import -window "$window" "$out/$name.png"
    xdotool type --delay 2 'exit'
    xdotool key Return
    wait "$term"
}
capture plain "$url"
capture changelist "'${url}?_admin_timing=1'"
capture add "-H 'X-Admin-Timing: 1' ${url}add/"
