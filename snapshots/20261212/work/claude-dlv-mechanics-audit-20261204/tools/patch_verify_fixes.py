"""Fixes found by verify_live.py on 2026-12-07 (Claude). Edits copies in place:
  python patch_verify_fixes.py <dir holding EDAN and text/english/export_VnVs.txt>
 - wise_man (Kingdoms Americas ancillary restored 12-05) points at wise_man.tga, which no pack or folder has
   (system.log: Failed to find ancillary image). Use academic_scholar.tga until the art thread supplies one.
 - Trait PaganPriest level Pagan_High_Priest has no Description/EffectsDescription text (hidden trait, but a
   missing key is still a missing key). Adds the two lines, matching Pagan_Priest's."""
import sys, os, re
d = sys.argv[1]
p = os.path.join(d, 'export_descr_ancillaries.txt')
t = open(p, 'rb').read().decode('latin-1')
t2, n = re.subn(r'(?m)^(Ancillary wise_man\s*\r?\n(?:[ \t].*\r?\n)*?[ \t]*Image[ \t]+)wise_man\.tga', r'\1academic_scholar.tga', t)
if n != 1: sys.exit('wise_man image line: %d' % n)
open(p, 'wb').write(t2.encode('latin-1'))
q = os.path.join(d, 'text', 'english', 'export_VnVs.txt')
b = open(q, 'rb').read(); assert b[:2] == b'\xff\xfe'
s = b[2:].decode('utf-16-le')
if '{Pagan_High_Priest_desc}' in s: sys.exit('Pagan_High_Priest text already present')
nl = '\r\n' if '\r\n' in s else '\n'
s = s.rstrip('\r\n') + nl + nl.join(['{Pagan_High_Priest_desc}\tA keeper of the old rites, foremost among the priests of his people.',
                                     '{Pagan_High_Priest_effects_desc}\tNo Effects']) + nl
open(q, 'wb').write(b[:2] + s.encode('utf-16-le'))
print('verify fixes: wise_man image -> academic_scholar.tga; +2 Pagan_High_Priest keys')
