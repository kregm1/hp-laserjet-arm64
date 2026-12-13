#!/bin/bash
DIR=/Library/Printers/HPHostBasedArm64
if [ -f "$DIR/diagnose.sh" ]; then
    /bin/bash "$DIR/diagnose.sh"
else
    /usr/bin/sw_vers
    /usr/bin/uname -m
    echo 'The HP P1100 ARM64 driver is not installed.'
fi
echo
read -r -p 'Press Enter to close this window. '
