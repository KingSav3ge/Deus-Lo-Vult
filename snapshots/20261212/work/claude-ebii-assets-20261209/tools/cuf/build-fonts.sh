#!/bin/sh
# This script attempts to build all EB II CUF font files
cd "`dirname $0`"
if [ -z "$ftp_user" ]
then
    . "$PWD/../installers/build-tool.sh"
fi
update_mods ftp_sync cuf-ttf-data-files data/fonts/data "&&" run_ebc_script font data/fonts