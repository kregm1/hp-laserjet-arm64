#!/bin/bash
DIR=/Library/Printers/HPHostBasedArm64
if [ -f "$DIR/configure-printer.sh" ]; then
    /usr/bin/sudo /bin/bash "$DIR/configure-printer.sh"
else
    echo 'Install the locally built HP P1100 ARM64 package first.'
fi
echo
read -r -p 'Press Enter to close this window. '
