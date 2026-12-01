#!/bin/sh
# usage: fetch_tiles.sh Z YMIN YMAX ; fetches all x for rows YMIN..YMAX into terrarium/Z/x_y.png
Z=$1; n=$((1<<Z)); y=$2
while [ $y -le $3 ]; do x=0; while [ $x -lt $n ]; do f=terrarium/$Z/${x}_${y}.png; [ -s $f ] || echo "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/$Z/$x/$y.png $f"; x=$((x+1)); done; y=$((y+1)); done
