import sys, unittest, hashlib
sys.path.insert(0, "src")
from bavib import (Registry, SLOTS, AdapterStub, commitment, FAMILIES,
                   FAMILY_COUNTS, EXAMPLE_LOGIN_SET, validate_login_set, quote_usd)
from bavib.commitments import ForbiddenDataError

H = lambda s: hashlib.sha256(s.encode()).hexdigest()
ACCT = H("account-1")

GOOD7 = ["passkey_webauthn","face_unlock_attest","nfc_tag","guardian_approval",
         "ppg_camera","finger_unlock_attest","device_attestation"]  # 7-of-21, weight 150
LOGIN3 = list(EXAMPLE_LOGIN_SET)  # face(Body)+passkey(Device)+touch(Context)
def proofs(r, ids): return {i: r.enrollments[i].commitment for i in ids}
def reg():
    r = Registry(ACCT, threshold_weight=60, delay_seconds=100)
    for sid in GOOD7 + ["offline_knowledge_hash","pin_knowledge","uwb_proximity",
                        "touch_dynamics","gait_motion"]:
        r.enroll(sid, H("c-"+sid), now=1000)
    return r

class T(unittest.TestCase):
    def test_21_slots_no_voice(self):
        self.assertEqual(len(SLOTS), 21)
        self.assertFalse(any("voice" in s.slot_id or "speech" in s.slot_id for s in SLOTS))
    def test_4_families_counts_sum_21_exactly_one_each(self):
        from collections import Counter
        self.assertEqual(len(FAMILIES), 4)
        self.assertEqual(FAMILY_COUNTS, {"body_biometric": 8,
            "device_hardware_possession": 7, "knowledge_secret": 2,
            "context_behavior_attestation": 4})
        self.assertEqual(sum(FAMILY_COUNTS.values()), 21)
        self.assertEqual(Counter(s.family for s in SLOTS), Counter(FAMILY_COUNTS))
        self.assertTrue(all(s.family in FAMILIES for s in SLOTS))
    def test_any7_two_families_accepted_advisory_shown(self):
        r = reg()  # body + device only = 2 families: advisory, not blocking
        two_fam = ["passkey_webauthn","face_unlock_attest","finger_unlock_attest",
                   "nfc_tag","device_attestation","ppg_camera","uwb_proximity"]
        ev = r.evaluate(two_fam)
        self.assertEqual(ev["family_count"], 2)
        self.assertFalse(ev["advisory_meets_family_breadth"])
        self.assertEqual(r.propose_recovery("2fam", two_fam, now=2, proofs=proofs(r, two_fam)).status, "pending")
    def test_7_of_21_any7_passes_advisory_strong(self):
        r = reg()
        p = r.propose_recovery("p1", GOOD7, now=2000, proofs=proofs(r, GOOD7))
        self.assertEqual(p.total_weight, 150)
        self.assertEqual(len(p.presented), 7)
        with self.assertRaises(ValueError): r.execute_recovery("p1", now=2050)  # delay
        self.assertEqual(r.execute_recovery("p1", now=2100).status, "executed")
        with self.assertRaises(ValueError): r.execute_recovery("p1", now=2200)  # one-time
    def test_fewer_than_7_rejected_even_at_high_weight(self):
        r = reg()  # 3 slots, weight 75 -- still not any-7-of-21
        with self.assertRaises(ValueError):
            r.propose_recovery("few", ["passkey_webauthn","face_unlock_attest","nfc_tag"], now=2000, proofs=proofs(r, ["passkey_webauthn","face_unlock_attest","nfc_tag"]))
    def test_any7_weakest_accepted_advisory_weak(self):
        # Plain any-7 per Mr. Redd: weakest 7 mount to recover; advisory
        # scoring shows weak, never blocks. Weakest-7 risk labeled plain.
        r = Registry(ACCT, threshold_weight=60, delay_seconds=0)
        weak = ["ppg_camera","gait_motion","touch_dynamics","bioimpedance","location_context","eeg_accessory","uwb_proximity"]
        for sid in weak: r.enroll(sid, H(sid), now=1)
        ev = r.evaluate(weak)
        self.assertTrue(ev["meets_count"]); self.assertFalse(ev["advisory_strong"])
        p = r.propose_recovery("w", weak, now=2, proofs=proofs(r, weak))
        self.assertEqual(r.execute_recovery("w", now=2).status, "executed")
    def test_any7_no_hardware_or_no_liveness_accepted(self):
        r = reg()
        self.assertEqual(r.propose_recovery("x", ["face_unlock_attest","finger_unlock_attest","nfc_tag","guardian_approval","ppg_camera","device_attestation","offline_knowledge_hash"], now=2, proofs=proofs(r, ["face_unlock_attest","finger_unlock_attest","nfc_tag","guardian_approval","ppg_camera","device_attestation","offline_knowledge_hash"])).status, "pending")
        self.assertEqual(r.propose_recovery("y", ["passkey_webauthn","nfc_tag","guardian_approval","device_attestation","offline_knowledge_hash","pin_knowledge","uwb_proximity"], now=2, proofs=proofs(r, ["passkey_webauthn","nfc_tag","guardian_approval","device_attestation","offline_knowledge_hash","pin_knowledge","uwb_proximity"])).status, "pending")
    def test_pricing_triple_first_gb_free(self):
        from decimal import Decimal
        self.assertEqual(quote_usd(1)["monthly_usd"], Decimal("0.00"))
        self.assertEqual(quote_usd(10)["monthly_usd"], Decimal("1.35"))
        self.assertEqual(quote_usd(10)["yearly_usd"], Decimal("16.20"))
        self.assertEqual(quote_usd(100)["monthly_usd"], Decimal("14.85"))
        self.assertEqual(quote_usd(1000)["monthly_usd"], Decimal("149.85"))
        self.assertEqual(quote_usd(1000)["yearly_usd"], Decimal("1798.20"))
        q = quote_usd(10)
        self.assertEqual(q["base_price_usd_per_gb_month"], Decimal("0.05"))
        self.assertEqual(q["price_usd_per_gb_month"], Decimal("0.15"))
        with self.assertRaises(ValueError): quote_usd(-1)
    def test_raw_and_voice_and_gmail_rejected(self):
        r = reg()
        with self.assertRaises(ForbiddenDataError):
            r.enroll("uwb_proximity", H("u"), payload={"raw_biometric": "x"})
        with self.assertRaises(ValueError): r.enroll("voiceprint", H("v"))
        with self.assertRaises(ForbiddenDataError):
            r.propose_recovery("g", GOOD7, payload={"gmail": "a@b.c"}, proofs=proofs(r, GOOD7))
        with self.assertRaises(ValueError): r.enroll("uwb_proximity", "not-a-hash")
    def test_duplicate_revoke_cancel_expiry(self):
        r = reg()
        with self.assertRaises(ValueError): r.enroll("nfc_tag", H("again"))
        with self.assertRaises(ValueError):
            r.propose_recovery("d", GOOD7 + ["passkey_webauthn"], now=2, proofs=proofs(r, GOOD7))
        r.propose_recovery("c", GOOD7, now=2000, proofs=proofs(r, GOOD7))
        r.cancel_recovery("c", now=2001)
        with self.assertRaises(ValueError): r.execute_recovery("c", now=9999)
        r.propose_recovery("e", GOOD7, now=2000, proofs=proofs(r, GOOD7))
        r.revoke("nfc_tag", now=2001)  # revocation during delay blocks execution
        with self.assertRaises(ValueError): r.execute_recovery("e", now=2100)
    def test_commitment_and_adapter_hash_only(self):
        c = commitment("bavib", "passkey_webauthn", H("salt"), H("attest"))
        self.assertEqual(len(c), 64)
        self.assertEqual(len(AdapterStub("face_unlock_attest").attest(H("challenge"), ACCT, "local-ok-token-1234")), 64)
        with self.assertRaises(ValueError): AdapterStub("speech")
    def test_login_3_body_device_context_all_required(self):
        r = reg()
        chosen = r.choose_login_set(LOGIN3, now=1001)
        self.assertEqual(set(chosen), {"body_biometric",
            "device_hardware_possession", "context_behavior_attestation"})
        self.assertTrue(r.verify_login(LOGIN3, proofs(r, LOGIN3))["login"])
        self.assertTrue(r.verify_login(list(reversed(LOGIN3)), proofs(r, LOGIN3))["login"])  # order-free
        with self.assertRaises(ValueError): r.verify_login(LOGIN3[:2], proofs(r, LOGIN3[:2]))       # subset
        with self.assertRaises(ValueError): r.verify_login(LOGIN3 + ["nfc_tag"], proofs(r, LOGIN3))  # 4
        with self.assertRaises(ValueError):  # substitute same family: no login
            r.verify_login(["finger_unlock_attest","passkey_webauthn","touch_dynamics"], proofs(r, ["finger_unlock_attest","passkey_webauthn","touch_dynamics"]))
        with self.assertRaises(ValueError):  # two Body, Context missing
            r.verify_login(["face_unlock_attest","finger_unlock_attest","passkey_webauthn"], proofs(r, ["face_unlock_attest","finger_unlock_attest","passkey_webauthn"]))
        with self.assertRaises(ValueError): validate_login_set(LOGIN3[:2])
        with self.assertRaises(ValueError): r.choose_login_set(LOGIN3)  # no overwrite
    def test_knowledge_recovery_only_never_login(self):
        for know in ("pin_knowledge", "offline_knowledge_hash"):
            with self.assertRaises(ValueError):  # Knowledge cannot replace Context
                validate_login_set(["face_unlock_attest","passkey_webauthn",know])
            with self.assertRaises(ValueError):  # nor be a 4th login thing
                validate_login_set(LOGIN3 + [know])
        # ...but Knowledge still counts in the 7-of-21 recovery pool:
        r = reg()
        ev = r.evaluate(["passkey_webauthn","face_unlock_attest","nfc_tag",
                         "guardian_approval","offline_knowledge_hash",
                         "pin_knowledge","device_attestation"])
        self.assertIn("knowledge_secret", ev["families"])
    def test_login_3_chosen_from_the_21_vars_224_sets(self):
        pool = {s.slot_id for s in SLOTS}
        self.assertTrue(set(LOGIN3) <= pool)  # chosen from the 21 vars
        self.assertEqual(8 * 7 * 4, 224)  # Body x Device x Context login sets
        with self.assertRaises(ValueError):  # outside the 21: not a login thing
            validate_login_set(["face_unlock_attest","passkey_webauthn","sms_code"])
        with self.assertRaises(ValueError):  # voice never counts, even for login
            validate_login_set(["voiceprint","passkey_webauthn","touch_dynamics"])
    def test_login_vs_recovery_separated(self):
        r = reg(); r.choose_login_set(LOGIN3, now=1001)
        with self.assertRaises(ValueError):  # login 3 alone is not recovery
            r.propose_recovery("login-not-recovery", LOGIN3, now=2000, proofs=proofs(r, LOGIN3))
        with self.assertRaises(ValueError):  # recovery 7 is not login
            r.verify_login(GOOD7, proofs(r, GOOD7))
        p = r.propose_recovery("rec", GOOD7, now=2000, proofs=proofs(r, GOOD7))  # recovery still 7-of-21
        r.execute_recovery("rec", now=2100)
        self.assertEqual(r.login_set, {})  # recovery resets login 3
        with self.assertRaises(ValueError): r.verify_login(LOGIN3, proofs(r, LOGIN3))
        for sid in LOGIN3:  # presented slots revoked anti-replay; re-enroll fresh
            if r.enrollments[sid].revoked: r.enroll(sid, H("fresh-"+sid), now=2150)
        r.choose_login_set(LOGIN3, now=2200)  # fresh login 3 after recovery
        self.assertTrue(r.verify_login(LOGIN3, proofs(r, LOGIN3))["login"])
    def test_login_revoked_and_change_requires_current_3(self):
        r = reg(); r.choose_login_set(LOGIN3, now=1001)
        new3 = ["finger_unlock_attest","nfc_tag","gait_motion"]
        with self.assertRaises(ValueError):  # wrong current 3 cannot rotate
            r.change_login_set(new3, new3, now=1002, proofs=proofs(r, new3))
        with self.assertRaises(ValueError):  # Knowledge cannot enter via change
            r.change_login_set(LOGIN3, ["finger_unlock_attest","nfc_tag","pin_knowledge"], now=1002, proofs=proofs(r, LOGIN3))
        r.change_login_set(LOGIN3, new3, now=1003, proofs=proofs(r, LOGIN3))
        self.assertTrue(r.verify_login(new3, proofs(r, new3))["login"])
        r.revoke("gait_motion", now=1004)
        with self.assertRaises(ValueError): r.verify_login(new3, proofs(r, new3))  # revoked blocks
    def test_chain_events_hash_only(self):
        r = reg(); r.propose_recovery("p", GOOD7, now=2000, proofs=proofs(r, GOOD7))
        for e in r.events:
            self.assertEqual(set(e), {"v","event","account","commitment","ts","record_hash"})

class DebitLedgerTests(unittest.TestCase):
    def ledger(self):
        from bavib.debit import DebitLedger
        d = DebitLedger(); d.deposit("alice", 10_000_000)  # $10 prepaid
        d.set_mandate("alice", 2_000_000, 5_000_000, expiry=10_000, now=100)
        return d
    def test_quote_triple_first_gb_free(self):
        from bavib.debit import quote_monthly_micro
        self.assertEqual(quote_monthly_micro(1_000), 0)          # 1 GB free
        self.assertEqual(quote_monthly_micro(10_000), 1_350_000) # 10 GB $1.35
        self.assertEqual(quote_monthly_micro(100_000), 14_850_000)
    def test_debit_inside_mandate_and_duplicate_guard(self):
        d = self.ledger()
        amt = d.debit_storage("owner", "alice", 10_000, "inv-1", now=200)
        self.assertEqual(amt, 1_350_000)
        self.assertEqual(d.prepaid["alice"], 10_000_000 - 1_350_000)
        self.assertEqual(d.accrued_revenue, 1_350_000)
        with self.assertRaises(ValueError):  # same invoice never debits twice
            d.debit_storage("owner", "alice", 10_000, "inv-1", now=201)
    def test_no_mandate_revoked_expired_caps(self):
        from bavib.debit import DebitLedger
        d = DebitLedger(); d.deposit("bob", 10_000_000)
        with self.assertRaises(ValueError):  # no mandate, no debit
            d.debit_storage("owner", "bob", 10_000, "i1", now=1)
        d = self.ledger(); d.revoke_mandate("alice")
        with self.assertRaises(ValueError):  # revoked: future debits stop
            d.debit_storage("owner", "alice", 10_000, "i2", now=200)
        d = self.ledger()
        with self.assertRaises(ValueError):  # expired
            d.debit_storage("owner", "alice", 10_000, "i3", now=10_000)
        with self.assertRaises(ValueError):  # over per-debit cap ($14.85 > $2)
            d.debit_storage("owner", "alice", 100_000, "i4", now=200)
        for n in range(3):  # total cap $5: 3 x $1.35 ok, 4th exceeds
            d.debit_storage("owner", "alice", 10_000, f"t{n}", now=200)
        with self.assertRaises(ValueError):
            d.debit_storage("owner", "alice", 10_000, "t3", now=200)
    def test_pause_blocks_debit_not_withdraw_and_revenue_only(self):
        d = self.ledger()
        d.debit_storage("owner", "alice", 10_000, "inv-1", now=200)
        d.set_paused("owner", True)
        with self.assertRaises(ValueError):
            d.debit_storage("owner", "alice", 10_000, "inv-2", now=201)
        self.assertEqual(d.withdraw_prepaid("alice", 1_000_000), 7_650_000)
        self.assertEqual(d.withdraw_revenue("owner"), 1_350_000)  # accrued only
        with self.assertRaises(ValueError):  # prepaid is not revenue
            d.withdraw_revenue("owner")
        with self.assertRaises(ValueError):  # non-owner cannot debit
            d.debit_storage("mallory", "alice", 10_000, "inv-3", now=202)

class PaymentOpeningTests(unittest.TestCase):
    def test_usdc_polygon_primary_exact(self):
        from bavib.payments import (PAYMENT_METHODS, POLYGON_CHAIN_ID,
            USDC_POLYGON, USDC_DECIMALS, validate_usdc_polygon)
        self.assertEqual(POLYGON_CHAIN_ID, 137)
        self.assertEqual(USDC_POLYGON,
                         "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359")
        self.assertEqual(USDC_DECIMALS, 6)
        validate_usdc_polygon(137, USDC_POLYGON.lower(), 6)  # ok
        for bad in [(1, USDC_POLYGON, 6), (137, "0x" + "0"*40, 6),
                    (137, USDC_POLYGON, 18)]:
            with self.assertRaises(ValueError):
                validate_usdc_polygon(*bad)
        primary = [m for m in PAYMENT_METHODS if m["primary"]]
        self.assertEqual([m["id"] for m in primary], ["usdc_polygon"])
        self.assertTrue(all(not m["enabled"] for m in PAYMENT_METHODS))
    def test_stripe_disabled_placeholder_names_only(self):
        from bavib.payments import stripe_status, start_checkout
        st = stripe_status({})
        self.assertFalse(st["enabled"]); self.assertFalse(st["credentials_present"])
        self.assertEqual(len(st["missing_env_names"]), 3)
        st = stripe_status({"STRIPE_SECRET_KEY": "x",
                            "STRIPE_PUBLISHABLE_KEY": "y",
                            "STRIPE_WEBHOOK_SECRET": "z"})
        self.assertFalse(st["enabled"])  # still disabled until reviewed
        self.assertNotIn("x", str(st))   # values never echoed
        for m in ("usdc_polygon", "stripe", "paypal", "gpay"):
            with self.assertRaises(ValueError):  # nothing charges today
                start_checkout(m)
    def test_duplicate_payment_never_credits_twice(self):
        from bavib.debit import DebitLedger
        d = DebitLedger()
        d.deposit("alice", 5_000_000, payment_id="pay-1")
        with self.assertRaises(ValueError):
            d.deposit("alice", 5_000_000, payment_id="pay-1")
        self.assertEqual(d.prepaid["alice"], 5_000_000)

if __name__ == "__main__":
    unittest.main()

class ReviewFixTests(unittest.TestCase):
    def test_ids_alone_never_login_or_recover(self):
        r = reg(); r.choose_login_set(LOGIN3, now=1001)
        with self.assertRaises(ValueError): r.verify_login(LOGIN3)
        with self.assertRaises(ValueError): r.verify_login(LOGIN3, {i: H("wrong") for i in LOGIN3})
        with self.assertRaises(ValueError): r.propose_recovery("ids", GOOD7, now=2000)
    def test_nested_camel_raw_rejected(self):
        from bavib.commitments import assert_no_raw
        for bad in ({"meta": {"raw_biometric": "x"}}, {"rawBiometric": "x"},
                    {"gmail_address": "a@b"}, {"items": [{"templateData": "x"}]}):
            with self.assertRaises(ValueError): assert_no_raw(bad)
    def test_config_cannot_weaken_rulings(self):
        for kw in ({"min_presented": 1}, {"total_slots": 12},
                    {"delay_seconds": 999999, "proposal_ttl_seconds": 1},
                    {"threshold_weight": True}):
            with self.assertRaises(ValueError): Registry(ACCT, **kw)
    def test_proposal_id_no_reuse_and_recovery_anti_replay(self):
        r = reg(); r.choose_login_set(LOGIN3, now=1001)
        r.propose_recovery("once", GOOD7, now=2000, proofs=proofs(r, GOOD7))
        r.execute_recovery("once", now=2100)
        with self.assertRaises(ValueError):
            r.propose_recovery("once", GOOD7, now=2200, proofs=proofs(r, GOOD7))
        with self.assertRaises(ValueError):  # presented slots revoked on execute
            r.propose_recovery("again", GOOD7, now=2200, proofs=proofs(r, GOOD7))
    def test_commitment_reuse_and_bool_weight_rejected(self):
        r = reg()
        with self.assertRaises(ValueError): r.enroll("gait_motion", H("c-nfc_tag")) if False else r.enroll("iris_where_present", H("c-nfc_tag"))
        with self.assertRaises(ValueError): r.enroll("iris_where_present", H("new"), weight=True)
    def test_debit_scoped_ids_and_spent_carry(self):
        from bavib.debit import DebitLedger
        d = DebitLedger()
        for who in ("alice", "bob"):
            d.deposit(who, 10_000_000, payment_id="pay-1")  # same id, diff payer ok
            d.set_mandate(who, 2_000_000, 5_000_000, expiry=10_000, now=1)
            d.debit_storage("owner", who, 10_000, "inv-1", now=2)  # scoped invoice
        with self.assertRaises(ValueError): d.deposit("alice", 1, payment_id="pay-1")
        d.set_mandate("alice", 2_000_000, 5_000_000, expiry=10_000, now=3)
        self.assertEqual(d.mandates["alice"].spent, 1_350_000)  # never resets
        with self.assertRaises(ValueError): d.deposit("alice", True)
    def test_pricing_micro_aligns_debit(self):
        from bavib.debit import quote_monthly_micro
        self.assertEqual(quote_usd("10")["monthly_micro_usd"], quote_monthly_micro(10_000))
        self.assertEqual(quote_usd("1.001")["monthly_micro_usd"], 150)
        with self.assertRaises(ValueError): quote_usd(True)
    def test_stripe_whitespace_not_credentials(self):
        from bavib.payments import stripe_status
        st = stripe_status({"STRIPE_SECRET_KEY": " ", "STRIPE_PUBLISHABLE_KEY": " ",
                            "STRIPE_WEBHOOK_SECRET": " "})
        self.assertFalse(st["credentials_present"])
