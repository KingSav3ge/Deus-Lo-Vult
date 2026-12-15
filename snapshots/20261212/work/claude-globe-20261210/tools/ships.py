"""Ship movement +3%: the admiral type's starting_action_points 500 -> 515. usage: ships.py IN OUT"""
import sys, re
t = open(sys.argv[1], 'rb').read(); a = re.search(rb'(?m)^type\s+admiral\b', t); assert a
m = re.compile(rb'starting_action_points(\s+)500\b').search(t, a.end()); assert m and m.start() - a.end() < 400, 'admiral action points not found'
open(sys.argv[2], 'wb').write(t[:m.start()] + b'starting_action_points' + m.group(1) + b'515' + t[m.end():]); print('admiral action points 500 -> 515')
