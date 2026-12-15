#!/bin/sh
# Script to build strings.bin files that the game cannot regenerate itself (anymore)
cd "`dirname $0`"
if [ -z "$ftp_user" ]
then
    . "$PWD/../installers/build-tool.sh"
fi
update_mods run_ebc_script text data/text