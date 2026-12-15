#!/bin/sh
# Script to build the CUF tool, CUF files and strings.bin files in one go
cd "`dirname $0`"
if [ -z "$ftp_user" ]
then
    . "$PWD/../installers/build-tool.sh"
fi
build_tool ant CUF && update_mods ftp_sync cuf-ttf-data-files data/fonts/data "&&" run_ebc_script "'font & text'" '"data/fonts data/text"' '"font text"'
