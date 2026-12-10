"""Portable recovery wire and authenticated admission tests."""

import copy
import os
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import test_auneya_recipient_recovery_v28 as base
import auneya_portable_recovery_v29 as portable
import auneya_recipient_recovery_v28 as recovery
import auneya_keeper_challenge_v26 as challenge


class PortableRecoveryTests(base.RecipientRecoveryTests):

    def prepare_portable(self):
        context, group, responses = self.prepare_recovery()

        raw = portable.create(
            self.zero,
            group,
            responses,
            [self.first_cert],
        )

        return context, raw

    def apply_portable(self, context, raw):
        return portable.apply(raw, *context)

    def test_v29_roundtrip(self):
        context, raw = self.prepare_portable()

        self.assertEqual(
            portable.encode(portable.decode(raw)),
            raw,
        )

        self.assertEqual(
            len(portable.bundle_id(raw)),
            64,
        )

        report = self.apply_portable(context, raw)

        self.assertTrue(report["state_committed"])
        self.assertTrue(report["challenge_consumed"])
        self.assertFalse(report["production_network_ready"])
        self.assertFalse(report["economic_activation"])

        self.assert_floor(
            (context, None, None),
            self.floor1,
        )

    def test_v29_offline_verification(self):
        context, raw = self.prepare_portable()

        with recovery.transaction(context[0]) as db:
            sequence, checkpoint = recovery.current_position(
                db, self.pin, self.zero
            )

        report = portable.verify(
            raw,
            *context[1:],
            sequence,
            checkpoint,
        )

        self.assertEqual(
            report["status"],
            "PORTABLE_RECOVERY_VERIFIED",
        )
        self.assertFalse(report["state_committed"])
        self.assertFalse(report["challenge_consumed"])

        self.assert_floor(
            (context, None, None),
            self.zero,
        )

        self.apply_portable(context, raw)

    def test_v29_noncanonical_wire(self):
        _, raw = self.prepare_portable()

        for invalid in (
            b" " + raw,
            raw + b"\n",
            raw + b"{}",
            b"\xff" + raw,
            raw[:-1],
            b"\xef\xbb\xbf" + raw,
            raw.replace(b'"format":', b'"format" :', 1),
        ):
            with self.subTest(invalid=invalid[:30]):
                with self.assertRaises(ValueError):
                    portable.decode(invalid)

    def test_v29_duplicate_fields(self):
        _, raw = self.prepare_portable()

        invalid = (
            b'{"format":"duplicate",'
            + raw[1:]
        )

        with self.assertRaises(ValueError):
            portable.decode(invalid)

    def test_v29_numeric_rejection(self):
        for invalid in (
            b'{"n":1.0}',
            b'{"n":NaN}',
            b'{"n":Infinity}',
            b'{"n":9007199254740992}',
        ):
            with self.assertRaises(ValueError):
                portable.decode(invalid)

    def test_v29_wire_size_limit(self):
        with self.assertRaises(ValueError):
            portable.decode(
                b"x" * (portable.MAX_WIRE + 1)
            )

    def test_v29_excessive_nesting(self):
        with self.assertRaises(ValueError):
            portable.decode(
                b"[" * 1500
                + b"0"
                + b"]" * 1500
            )

    def test_v29_unknown_field(self):
        _, raw = self.prepare_portable()
        bundle = portable.decode(raw)
        bundle["unauthorized"] = True

        with self.assertRaises(ValueError):
            portable.encode(bundle)

    def test_v29_external_floor_mismatch(self):
        context, raw = self.prepare_portable()

        bundle = portable.decode(raw)
        bundle["previous_floor"] = "f" * 64

        with self.assertRaises(ValueError):
            self.apply_portable(
                context,
                portable.encode(bundle),
            )

        self.assert_floor(
            (context, None, None),
            self.zero,
        )

    def test_v29_challenge_substitution(self):
        context, raw = self.prepare_portable()

        bundle = portable.decode(raw)
        bundle["group"]["nonce"] = "f" * 64

        with self.assertRaises(ValueError):
            self.apply_portable(
                context,
                portable.encode(bundle),
            )

        self.assert_floor(
            (context, None, None),
            self.zero,
        )

    def test_v29_group_commitment_mismatch(self):
        context, raw = self.prepare_portable()

        bundle = portable.decode(raw)
        bundle["group"]["expires"] -= 1

        with self.assertRaises(ValueError):
            self.apply_portable(
                context,
                portable.encode(bundle),
            )

        self.apply_portable(context, raw)

    def test_v29_forged_signature(self):
        context, raw = self.prepare_portable()

        bundle = portable.decode(raw)

        payload = bundle["responses"][0]["payload"]
        payload["challenge"]["nonce"] = "f" * 64

        with self.assertRaises(
            (ValueError, KeyError, TypeError)
        ):
            self.apply_portable(
                context,
                portable.encode(bundle),
            )

        self.assert_floor(
            (context, None, None),
            self.zero,
        )

        self.apply_portable(context, raw)

    def test_v29_duplicate_keeper(self):
        context, raw = self.prepare_portable()

        bundle = portable.decode(raw)

        bundle["responses"] = [
            copy.deepcopy(bundle["responses"][0])
            for _ in range(2)
        ]

        with self.assertRaises(ValueError):
            self.apply_portable(
                context,
                portable.encode(bundle),
            )

    def test_v29_insufficient_quorum(self):
        context, raw = self.prepare_portable()
        bundle = portable.decode(raw)
        bundle["responses"] = bundle["responses"][:1]

        with self.assertRaises(ValueError):
            self.apply_portable(
                context,
                portable.encode(bundle),
            )

    def test_v29_replay(self):
        context, raw = self.prepare_portable()

        self.apply_portable(context, raw)

        with self.assertRaises(ValueError):
            self.apply_portable(context, raw)

    def test_v29_expired(self):
        context, raw = self.prepare_portable()
        bundle = portable.decode(raw)

        with patch.object(
            challenge,
            "clock_now",
            return_value=bundle["group"]["expires"],
        ):
            with self.assertRaises(ValueError):
                self.apply_portable(context, raw)

    def test_v29_concurrent_admission(self):
        context, raw = self.prepare_portable()

        def run(_):
            try:
                self.apply_portable(context, raw)
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(
                executor.map(run, range(2))
            )

        self.assertEqual(sorted(outcomes), [False, True])

    def test_v29_symlink_rejected(self):
        _, raw = self.prepare_portable()

        source = self.directory / "bundle.json"
        source.write_bytes(raw)

        link = self.directory / "bundle-link.json"
        link.symlink_to(source)

        with self.assertRaises(OSError):
            portable.load(link)

    def test_v29_fifo_rejected(self):
        fifo = self.directory / "bundle.fifo"
        os.mkfifo(fifo)

        with self.assertRaises(ValueError):
            portable.load(fifo)
