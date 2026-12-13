#!/bin/sh
cd="`dirname $0`";
script="$PWD/CUF/cuf.sh";

cd "rtf";

$script -nox rtf.js && $script -rl;

if [ $? != 0 ]
then
  echo "Failed to generate an RTF file: exit code: $?";
  echo "There may be logs left in '$PWD'";
  echo "To remove them you can use:";
  echo "";
  echo "cd \"$PWD\";";
  echo "$script -rl;";
  echo "";
fi
