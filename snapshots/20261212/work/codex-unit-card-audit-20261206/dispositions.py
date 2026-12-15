from pathlib import Path
import csv,re,json,collections,zipfile
W=Path(__file__).parent
notes=[
('Equipment fit, art style review','Foot skirmisher with spear-class javelin and shield cues, matching at a glance; exact throwing pose not established.'),
('Equipment fit','Foot spearmen and shield cues; card and info shield shapes differ; check upgrade/formation style before sign-off.'),
('Equipment fit','Foot spear/shield visible; distinct robe treatment between card and info.'),
('Equipment fit, style review','Both mounted; armour treatment differs between card and info.'),
('Equipment fit, weapon check','Camel visible in both; gun detail is not clear at sample size.'),
('Equipment fit, style review','Foot skirmisher with shield and throwing-weapon cues; details not conclusive.'),
('Art alignment review','Card shows lightly outfitted infantry and round shield; info shows substantial torso/head armour and different weapon presentation. Check model texture/armour tier.'),
('Equipment fit','Both show heavy foot soldier and a long shaft weapon; equipment details should be checked against model.'),
('Equipment fit','Camel rider and spear cues in info; very similar portrait to Camel Gunners, compare uniqueness.'),
('Equipment fit, style review','Both depict foot infantry with melee/shield cues; armour palette differs.'),
('Missing info','Three exact card paths, no exact info at known target paths. Match Georgian heavy-horse lancer; establish armour terms before approving new copy.'),
('Wrong-format/wrong-subject info','432x172 info artwork shows mounted figures in a banner rather than the live Welsh swordsman. Card has crusader-style cross insignia; replace as a deliberate pair. Text says may ride to battle, but live EDU deploys on foot.'),
('Equipment fit, donor review','Both mounted; info emphasizes lances, while card uses generic mailed donor cavalry.'),
('Equipment fit, donor review','Armoured foot melee equipment; generic donor model, no clear class conflict in sample.'),
('Shared donor; descriptor/armour check','Byte-identical with Woodland Stalkers, and both use Aztec_Spear_Throwers + javelin4/mace; Heavy descriptor specifies thick quilted armour, not obvious in sample.'),
('Weapon-art mismatch candidate','Bronze axe in title and live EDU; sampled card shows bundle-like club, not axe; info does not clearly establish axe. Confirm on mesh and choose aligned art.'),
('Info weapon clarity review','Bow unambiguous in card, not obvious in sampled info.'),
('Equipment fit, donor review','Shield/club cues compatible with Jaguar Warriors donor; unique role visual not established.'),
('Shared donor; distinct identity absent','Card and info exactly match Heavy Atlatl Warriors in samples; sport same Aztec_Spear_Throwers and javelin/mace weapon entries. Woodland text fits hide_long_grass + hide_forest; regional image identity unresolved.')]
p=W/'TARGET-19-LIVE-READBACK.csv'
with p.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
with (W/'TARGET-19-DISPOSITIONS.csv').open('w',encoding='utf-8-sig',newline='') as f:
 fields=list(rows[0])+['disposition','observations'];wr=csv.DictWriter(f,fields);wr.writeheader()
 for r,(d,o) in zip(rows,notes,strict=True):wr.writerow(dict(r,disposition=d,observations=o))

