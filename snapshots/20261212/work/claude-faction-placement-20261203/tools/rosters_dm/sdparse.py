import re
def txt(p):
    page=None;cur=None;out={}
    for l in open(p,encoding='latin-1').read().replace('\r','').split('\n'):
        l=l.strip()
        if l.startswith('tga='):page=l[4:].lower()
        elif l.startswith('entry='):cur=l[6:]
        elif l.startswith('topleft=') and cur:tl=tuple(map(int,l[8:].split(',')))
        elif l.startswith('bottomright=') and cur:
            br=tuple(map(int,l[12:].split(',')));out[cur]=(page,tl[0],tl[1],br[0]-tl[0]+1,br[1]-tl[1]+1);cur=None
    return out
def xml(p):
    page=None;out={}
    for l in open(p,encoding='utf-8').read().split('\n'):
        m=re.search(r'<page file="([^"]+)"',l)
        if m:page=m.group(1).lower()
        m=re.search(r'<sprite name="([^"]+)" x="(\d+)" y="(\d+)" w="(\d+)" h="(\d+)"',l)
        if m:out[m.group(1)]=(page,)+tuple(map(int,m.groups()[1:]))
    return out
