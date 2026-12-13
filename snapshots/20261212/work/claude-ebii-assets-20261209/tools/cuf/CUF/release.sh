#!/bin/sh
src_dir=`dirname $0`
. "$src_dir/../../installers/release-tool.sh" && release_project ant setup_ebc post_release pre_release copy_source_libs_properties