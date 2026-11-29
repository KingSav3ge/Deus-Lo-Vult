"""Review the exact canonical receiver locally."""
import json
import os
from pathlib import Path
import unittest

import replay


class AuthoringReview(unittest.TestCase):
    def test_selected_blob_and_only_one_token_with_exact_inverse(self):
        body = Path(os.environ["LEICESTER_SOURCE_TEST"]).read_bytes()
        manifest = json.loads(Path(__file__).with_name("PATCH.json").read_bytes())
        result = replay.replay(body)
        offset, line, before, after = replay.PROFILES["authoring"]
        self.assertEqual((manifest["offset"], manifest["line"]), (offset, line))
        self.assertEqual(tuple(manifest["before"]), before)
        self.assertEqual(tuple(manifest["after"]), after)
        self.assertEqual(body[:offset], result[:offset])
        self.assertEqual(body[offset:offset + 8], b"Peasants")
        self.assertEqual(result[offset:offset + 12], b"Town Militia")
        self.assertEqual(body[offset+8:], result[offset+12:])
        self.assertEqual(replay.replay(result, inverse=True), body)

    def test_reject_wrong_profile_unexpected_token_and_reapply(self):
        body = Path(os.environ["LEICESTER_SOURCE_TEST"]).read_bytes()
        result = replay.replay(body)
        for foreign, profile in ((body, "runtime"), (result, "authoring"),
                                 (body[:40526] + b"Townland" + body[40534:], "authoring")):
            with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, "input pin"):
                replay.replay(foreign, profile)


if __name__ == "__main__":
    unittest.main()
