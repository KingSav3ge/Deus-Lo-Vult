#!/bin/sh
# This script builds the CUF tool from source, or fetches it from the FTP server if Ant is not installed
cd "`dirname $0`"
if [ -z "$ftp_user" ]
then
    . "$PWD/../installers/build-tool.sh"
fi
build_tool ant CUF
