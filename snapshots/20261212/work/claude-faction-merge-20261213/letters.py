"""BCBuff faction start letters -> DLVA, moved from 1174 to 1180. Add only. Text comes from the donor file; only the edits below differ.
usage: letters.py LIVE_DATA OUT_DATA"""
import re, sys, os, struct
from PIL import Image
D, O = sys.argv[1:3]; B = 'C:/Users/ian_c/Documents/DLVA/Sources/BCBuff/data'
CS = '/world/maps/campaign/imperial_campaign/campaign_script.txt'; HE = '/text/english/historic_events.txt'
src = open(B + '/data/text/historic_events.txt', encoding='utf-16').read()
body = {k: v for k, v in re.findall(r'\{(\w+)_INTRODUCTION_BODY\}(.*?)(?=\{[A-Z0-9_]+\}|\Z)', src, re.S)}
title = {k: v.strip() for k, v in re.findall(r'\{(\w+)_INTRODUCTION_TITLE\}([^{\r\n]*)', src)}
# donor key: (dlva factions, donor picture, title override, [(old, new)])
L = {
'KWAREZM': (['khwarezm'], 'middle_eastern/KWAREZM', None, [
  ('What strength does my brother truly hold as Shah? None at all.', 'What strength does my brother truly hold, now that I sit in Urgench and he calls himself Shah at Merv? None at all.'),
  ('Not the cunning of Muayyid Ay-Aba, nor the famed prowess', 'Muayyid Ay-Aba took up his cause, and I had his head for it. Not the riders of the Gurkhan, nor the famed prowess'),
  ('Least of all my present ally, the Khan of the Kara-Khitai, who swears me steadfast friendship while his agents work to fasten their yoke upon my neck.', 'Least of all the Khan of the Kara-Khitai, who helped me to this throne, and whose agents then came to fasten their yoke upon my neck.')]),
'BAVANDID': (['bavandids'], 'middle_eastern/fars', None, []),
'KOJ': (['jerusalem'], 'northern_european/koj', None, [
  ('IIn the name', 'In the name'), ('eleven hundred and seventy-five', 'eleven hundred and eighty'),
  ('Humphrey of Toron, our constable, sees it.', 'Humphrey of Toron, our constable, saw it until his wounds took him last year.'),
  ('Odo of Saint Amand, who commands the Templars, sees it.', 'Odo of Saint Amand, who commanded the Templars, saw it, and he died in a Saracen prison.'),
  ('has swallowed Egypt and reaches now for Syria', 'has swallowed Egypt and Damascus and reaches now for Aleppo'),
  ('The boy upon the throne went pale', 'The young King went pale'),
  ('The combined hosts of France and England wait upon our shores in our defence.', 'The kings of France and England have promised us their hosts.'),
  ('The counsel of Raymond is sound.', 'The truce we have sworn with him this year will not hold, and the counsel of Raymond is sound.')]),
'BYZANTIUM': (['byzantine_empire'], 'greek/byzantium', None, [
  ('My father means to break the Sultan Kilij Arslan once and for all and plant the Cross again upon the high passes of Phrygia.', 'Four years ago the Sultan Kilij Arslan broke us in the pass of Myriokephalon, and my father has not been the same man since. He means to plant the Cross again upon the high passes of Phrygia.'),
  ('My father has no living son to follow him, and the eyes of the empire turn to me. I am the heir to the throne of the Caesars, a girl among grey-bearded men who would sooner kneel to a Latin husband chosen for me than to a daughter of the purple.', 'My father is ailing, and the son who must follow him is a boy of ten with a Latin mother. I was heir to the throne of the Caesars before my brother was born, and I have not forgotten it. Now I am wed to Renier of Montferrat, and grey-bearded men watch the two of us and count the days.'),
  ('The Venetians grow fat upon our trade and insolent in our harbours. The Germans and the Pope quarrel over who shall call himself Emperor of the Romans, when there is only one, and he stands', 'The Venetians have not forgiven us the ships we seized. The German has made his peace with the Pope and calls himself Emperor of the Romans, when there is only one, and he stands'),
  ('I am young, and a woman, and they think me', 'I am a woman, and they think me')]),
'MAKURIA': (['makuria'], 'african/makuria', None, []),
'EGYPT': (['ayyubids'], 'middle_eastern/egypt', None, [
  ('what I saw upon the field in Syria,', 'what I saw upon the field in Syria four years ago,'),
  ('Said ud-Din, the rebel emir of Mosul', 'Sayf al-Din, the emir of Mosul'),
  ('gathered Egypt and now the cities of Syria into one hand.', 'gathered Egypt and Damascus into one hand. Only Aleppo and Mosul still stand apart.'),
  ('Damascus is waiting.', 'Aleppo is waiting.')]),
'KHITAN': (['qara_khitai'], 'eastern_european/khitan', None, [
  ('eleven hundred and forty-three', 'eleven hundred and forty-one'), ('a little after the middle of the tenth century', 'early in the tenth century'),
  ('We set Tekish upon their throne with our own hand, and now Khwarezm grows fat and grows insolent,', 'We set Tekish upon their throne with our own hand, and he has since put our envoy to death,')]),
'GHURID': (['ghurids'], 'middle_eastern/GHURID', 'The Road to India!', [
  ('We came to Islam only a generation ago, in the year eleven hundred and forty-nine, and we hunger', 'We came late to Islam among the peoples of these mountains, and we hunger'),
  ('We dealt them a crippling blow in the year eleven hundred and fifty-two, and they have not yet recovered from it.', 'Our uncle burned Ghazni in the year eleven hundred and fifty-one, my brother has held the city these seven years, and the last of their line keeps a lesser court at Lahore.'),
  ('Prithviraj, an Indian king with no great ally at his back, sits near the Khyber Pass and guards', 'Prithviraj, the young king at Ajmer, has no great ally at his back, and he guards'),
  ('Ghazni is waiting to be crushed.', 'Lahore is waiting to be taken.')]),
'KYPCHAK': (['cumans'], 'eastern_european/kypchak', None, []),
'KYIV': (['kyiv'], 'greek/kievan_rus', None, [
  ('since before our young lord Sviatoslav', 'since before our lord Sviatoslav'),
  ('To the west wait the Cumans,', 'To the south wait the Cumans,'), ('To the south the Greeks remain a power,', 'Beyond them the Greeks remain a power,')]),
'VLADIMIR': (['vladimir'], 'greek/vladimir', None, []),
'ARMENIA': (['cilicia'], 'greek/armenia', None, [
  ('bought our safety for two hundred years', 'bought our safety for a time'), ('took Cyprus from the Byzantines', 'plundered Cyprus under the noses of the Byzantines'),
  ('And now it is the year eleven hundred and seventy-four, and we are only lately delivered', 'And now it is the year eleven hundred and eighty, and we are five years delivered'),
  ('The Muslim prince Mleh ruled', 'The apostate Mleh ruled'),
  ('Mleh cowers behind the walls of Vahka with no strength left in his hands.', 'Mleh is dead at the hands of his own soldiers.')]),
'ZENGID': (['zengids_aleppo', 'zengids_mosul'], 'middle_eastern/ZENGID', None, [('thirty years in my grave', 'four and thirty years in my grave')]),
'OMAN': (['nabhani'], 'middle_eastern/Oman', None, [
  ('We have chosen our Imam, and the choosing keeps me wakeful, for I know what we are asking of him.', 'Yet we have no Imam now. The maliks of the house of Nabhan rule in his place, and it is a malik I must counsel, and that keeps me wakeful.'),
  ('holds its ground under its Imam.', 'holds its ground under its malik.'),
  ('The ulama elected him, as we have done again, and', 'The ulama elected him, and'),
  ('The Sultan of Masqat is beaten. The sheikhs have bowed to the authority of the Imam.', 'The lords of the coast are beaten. The sheikhs have bowed to the authority of the malik.'),
  ("beneath our Imam's hand", "beneath our malik's hand")]),
'UYUNID': (['uyunids_qatif'], 'middle_eastern/UYUNID', None, [
  ('won back all that was lost, and they rule us to this day, rebuilding what two decades of war tore down.', 'won back all that was lost, and their house rules us to this day, rebuilding what two decades of war tore down.'),
  ('These three brothers are the very image', 'The lords of that house are the very image')]),
'GEORGIA': (['georgia'], 'greek/georgia', None, [
  ('My father has begun to set me beside him in the business of rule,', 'Two years ago my father crowned me to rule beside him,'), ('seventeenth year', 'twenty-fourth year')]),
'TURKS': (['rum'], 'middle_eastern/SELJUK', None, [
  ('The Greeks you scorn so freely stand at my side now, brother.', 'The Greeks you bled at Myriokephalon have forgotten nothing, and they stand at my side still, brother.'),
  ('have come before the walls of Ankara to take', 'will come before the walls of Ankara to take')]),
'FARS': (['salghurids'], 'middle_eastern/fars', None, [('Atabeg Zangi?', 'Atabeg Takla, son of Zangi?')]),
'ELDEGUZID': (['persians'], 'middle_eastern/SELJUK', None, [
  ('eleven hundred and thirty-eight', 'eleven hundred and thirty-nine'),
  ('And in this year, eleven hundred and seventy-three, our own plans', 'And some years past our own plans'),
  ('I watched it break him.', 'I watched it break him, and then we buried him.')]),
'ABBASID': (['abbasids'], 'middle_eastern/ABBASIDS', None, [('the Commander of the Faithful, al-Mustadi,', 'the new Commander of the Faithful, al-Nasir,')]),
'BOLGAR': (['volga_bulgaria'], 'eastern_european/BOLGAR', None, [
  ('let Bolghar itself fall as prey', 'let Bryakhimov fall as prey'), ('Bolghar is waiting to be avenged', 'Bryakhimov is waiting to be avenged'),
  ('And I, Ulug Mohammed Otyak Djangi, am riding', 'And I am riding')]),
}
def pic_out(p, q):   # live event pictures are 367x148, uncompressed 32-bit, bottom-up
    im = Image.open(p).convert('RGBA'); w, h = im.size
    if h > 148: y = (h - 148) // 3; im = im.crop((0, y, w, y + 148))
    assert im.size == (367, 148), (p, im.size)
    r, g, b, a = im.transpose(Image.FLIP_TOP_BOTTOM).split()
    open(q, 'wb').write(struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, 367, 148, 32, 8) + Image.merge('RGBA', (b, g, r, a)).tobytes())
HELD = {'GHAZNI', 'SINDH', 'PARAMARA', 'CHAUHAN', 'YEMEN', 'SELJUK'}
assert set(L) | HELD == set(body), (set(body) ^ (set(L) | HELD))
sm = open(D + '/descr_sm_factions.txt', encoding='latin-1').read()
cult = {re.match(r'\w+', b)[0]: re.search(r'(?m)^culture\s+(\w+)', b)[1] for b in re.split(r'(?m)^faction\s+', sm)[1:]}
txt = open(D + HE, encoding='utf-16', newline='').read(); cs = open(D + CS, encoding='latin-1', newline='').read()
assert 'DLVA LETTERS BEGIN' not in cs and 'DLVA_LETTER_' not in txt
nl = '\r\n' if '\r\n' in cs else '\n'; T, S = [], ['; DLVA LETTERS BEGIN: start letter for the player\'s faction (BCBuff 3.0 text, moved to 1180; work/claude-faction-merge-20261213/letters.py)']
for k, (facs, pic, ti, ed) in L.items():
    b = re.sub('Yel\ufffd', 'Yel\u00fc', body[k]); assert '\ufffd' not in b, k
    for o, n in ed: assert b.count(o) == 1, (k, o, b.count(o)); b = b.replace(o, n)
    b = re.sub(r'\s*(?:\\n\s*)+', r'\\n\\n', re.sub(r'\s*\r?\n\s*(?!\\n)', r'\\n\\n', b.strip())).strip()
    b = re.sub(r'(\\n)+$', '', b); assert '\n' not in b
    for f in facs:
        key = 'DLVA_LETTER_' + f.upper(); T += ['{%s_TITLE}%s' % (key, ti or title[k]), '{%s_BODY}%s' % (key, b)]
        S += ['monitor_event FactionTurnStart FactionType ' + f, '\tand FactionIsLocal', '\tand I_TurnNumber <= 1',
              '\thistoric_event ' + key, '\tterminate_monitor', 'end_monitor']
        q = O + '/ui/%s/eventpics/%s.tga' % (cult[f], key); os.makedirs(os.path.dirname(q), exist_ok=True); pic_out(B + '/ui/%s_introduction.tga' % pic.replace('/', '/eventpics/'), q)
S += ['; DLVA LETTERS END', '']
i = cs.rindex('wait_monitors'); cs2 = cs[:i] + nl.join(S) + nl + cs[i:]
for p, s, e in ((CS, cs2, 'latin-1'), (HE, txt.rstrip('\r\n') + '\r\n' + '\r\n'.join(T) + '\r\n', 'utf-16-le')):
    os.makedirs(os.path.dirname(O + p), exist_ok=True)
    open(O + p, 'wb').write((b'\xff\xfe' if e == 'utf-16-le' else b'') + s.lstrip('\ufeff').encode(e))
print(len(T) // 2, 'letters; longest', max(len(x) for x in T))
