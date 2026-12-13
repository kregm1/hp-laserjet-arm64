#!/bin/bash
DIR=/Library/Printers/HPHostBasedArm64
if [ -f "$DIR/uninstall.sh" ]; then
    /usr/bin/sudo /bin/bash "$DIR/uninstall.sh"
else
    echo 'The HP P1100 ARM64 driver is not installed.'
fi
echo
read -r -p 'Press Enter to close this window. '
