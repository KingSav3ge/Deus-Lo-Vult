import unittest
import replay


def synthetic():
    body = bytearray(b"\xff\xfe" + b"\x20\x00" * 220000)
    for pos, before, _, key in replay.EDITS:
        k = ("{" + key + "}").encode("utf-16le")
        v = before.encode("utf-16le")
        body[pos-len(k):pos+len(v)] = k + v
    return bytes(body)


class CaptionTest(unittest.TestCase):
    def test_target_values_and_inverse(self):
        a = synthetic()
        b = replay.patch(a)
        s = b.decode("utf-16le")
        self.assertIn("{Le_Puy_Province}Region of Le Puy", s)
        self.assertIn("{Le_Puy}Le Puy", s)
        self.assertEqual(replay.patch(b, True), a)

    def test_preserves_size_change_and_later_bytes(self):
        a = synthetic()
        b = replay.patch(a)
        self.assertEqual(len(b), len(a) + 2)
        self.assertEqual(a[413000:], b[413002:])

    def test_wrong_key_fails(self):
        a = synthetic().replace("{Le_Puy}".encode("utf-16le"), "{Le_Auy}".encode("utf-16le"))
        with self.assertRaisesRegex(ValueError, "unexpected keyed value"):
            replay.patch(a)

    def test_wrong_receiver_preimage_fails(self):
        with self.assertRaisesRegex(ValueError, "unexpected english receiver"):
            replay.verify(synthetic(), "english")

    def test_invalid_encoding_fails(self):
        with self.assertRaisesRegex(ValueError, "UTF-16LE"):
            replay.patch(b"unnamed")

