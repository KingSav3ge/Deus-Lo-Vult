"""Replace (or append) one generated block in a text file, between '; <TAG> BEGIN' and '; <TAG> END' lines.
usage: python replace_block.py LIVE_FILE BLOCK_FILE TAG OUT_FILE
Keeps the live file's line endings and encoding (latin-1 round trip). Fails if the tag appears more than once.
DLVA uses this for campaign_script.txt blocks (AI, REVEAL, WORKS ...) so several tools can own separate blocks
of one file and each rebuild only touches its own."""
import sys, re
live, blockf, tag, out = sys.argv[1:5]
s = open(live, 'rb').read().decode('latin-1')
nl = '\r\n' if '\r\n' in s else '\n'
blk = open(blockf, 'rb').read().decode('latin-1').replace('\r\n', '\n').strip('\n').replace('\n', nl)
pat = re.compile(r'^; %s BEGIN[^\r\n]*\r?\n.*?^; %s END[^\r\n]*$' % (re.escape(tag), re.escape(tag)), re.M | re.S)
found = pat.findall(s)
if len(found) > 1: sys.exit('tag %s appears %d times' % (tag, len(found)))
new = '; %s BEGIN%s%s%s; %s END' % (tag, nl, blk, nl, tag)
s = pat.sub(lambda m: new, s) if found else s.rstrip('\r\n') + nl + nl + new + nl
open(out, 'wb').write(s.encode('latin-1'))
print(('replaced' if found else 'appended'), tag, '->', out)
