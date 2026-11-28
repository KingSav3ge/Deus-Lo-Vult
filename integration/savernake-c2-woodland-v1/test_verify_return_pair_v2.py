import unittest
import verify_return_pair_v2 as v


def log(names=None, cut=False, bad=False):
    names=names or ["General William"] * 8
    pairs=list(zip(v.ROUTE,v.ROUTE[1:]))
    records=[]
    for i,(a,b) in enumerate(pairs[:7] if cut else pairs):
        name=names[i]
        records.append(f"{name}(1:army(2):england:general):MOVING_NORMAL:\n13:06:11.899 [system.rpt] [info] start({a[0]},{a[1]}):end({b[0]},{b[1]})")
        if not (bad and i==7):
            records.append(name+" - locomotion finished")
    return ("\n".join(records)+"\n").encode()


class RouteTest(unittest.TestCase):
    def test_randomized_names_by_arm(self):
        for actor in ("General William", "General Batholomew"):
            self.assertEqual(v.inspect(log([actor] * 8))["completed_count"], 8)

    def test_mixed_commanders_rejected(self):
        with self.assertRaisesRegex(ValueError,"mixed commanders"):
            v.inspect(log(["General William"]*7+["General Peter"]))

    def test_missing_return_rejected(self):
        with self.assertRaisesRegex(ValueError,"unfinished return"):
            v.inspect(log(cut=True))

    def test_issued_but_uncompleted_rejected(self):
        with self.assertRaisesRegex(ValueError,"completed locomotion"):
            v.inspect(log(bad=True))

    def test_legacy_provider_rejected(self):
        with self.assertRaisesRegex(ValueError,"legacy priority"):
            v.inspect(log()+b"map_heights.tga is newer than the lossless heights")
