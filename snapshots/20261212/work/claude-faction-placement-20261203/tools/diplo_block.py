"""Cut or restore the DLVA diplomacy block (start of diplomacy section .. end of DLVA starting vassals) in a descr_strat.
usage: diplo_block.py cut STRAT SAVE   |   diplo_block.py put STRAT SAVE   (put: re-inserted before the ;;; line preceding the regions section)"""
import sys,re
op,P,S=sys.argv[1:]
t=open(P,'rb').read().decode('latin-1'); nl='\r\n' if '\r\n' in t else '\n'
A='; >>>> start of diplomacy section'; Z='; <<<< end of DLVA starting vassals'
if op=='cut':
    i=t.find(A)
    if i<0: open(S,'w',encoding='latin-1').write(''); print('no block'); sys.exit()
    j=t.index(Z,i); j=t.index(nl,j)+len(nl)
    blk=t[i:j]; t=t[:i]+t[j:]
    open(S,'w',encoding='latin-1',newline='').write(blk); open(P,'wb').write(t.encode('latin-1')); print('cut',blk.count('faction_relationships'),'relationships')
else:
    blk=open(S,encoding='latin-1',newline='').read()
    if not blk: print('nothing'); sys.exit()
    blk=blk.replace('\r\n','\n').replace('\n',nl)
    r=t.index('start of regions section'); r=t.rfind(nl,0,r)+len(nl)
    k=t.rfind(nl,0,r-len(nl))+len(nl)
    ins=k if t[k:r].startswith(';;;') else r
    t=t[:ins]+blk+t[ins:]; open(P,'wb').write(t.encode('latin-1')); print('restored')
