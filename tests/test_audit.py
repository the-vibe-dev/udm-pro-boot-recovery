import json
import unittest
import zlib
from scripts.audit import DATA, audit, bootstrap, compare, slot, sequence
from scripts.compare_plan import verify


class Bench(unittest.TestCase):
    def test_expanded_plan(self):
        env = json.loads((DATA / "compact.json").read_text())
        plan = json.loads((DATA / "trial.json").read_text())
        self.assertEqual(verify(env, plan), 662)
        env["bl0"] = env["bl0"].replace("0fffcef5", "0fffcef4")
        with self.assertRaises(ValueError):
            verify(env, plan)

    def test_bootstrap(self):
        self.assertEqual(bootstrap(0x0fffcef5)["mode"], "disabled")
        self.assertEqual([bootstrap(i << 12)["mode"] for i in range(4)],
                         ["disabled", "I2C", "SPI slave", "I2C"])

    def test_failure(self):
        result = audit((DATA / "before.txt").read_text())
        self.assertTrue(result["preload_disabled"] and result["xhci_missing"])
        self.assertFalse(result["boot_markers_in_order"])

    def test_recovery(self):
        result = audit((DATA / "after.txt").read_text())
        self.assertTrue(result["preload_disabled"])
        self.assertTrue(result["same_order_and_values"])
        self.assertTrue(result["boot_markers_in_order"])
        self.assertEqual(result["kernel_starts"], 1)
        self.assertFalse(result["review"])

    def test_changed_trace(self):
        lines = (DATA / "after.txt").read_text().splitlines()
        lines[2], lines[3] = lines[3], lines[2]
        self.assertFalse(audit("\n".join(lines))["same_order_and_values"])
        self.assertFalse(audit("\n".join(lines[4:]))["same_order_and_values"])
        self.assertIn("Kernel panic", audit("Kernel panic")["review"])

    def test_compaction(self):
        env = json.loads((DATA / "compact.json").read_text())
        self.assertEqual(len(env), 58)
        self.assertIn("DEVICE_ID_REMOVED", env["bguard"])
        tokens = " ".join(env["bl"+str(i)] for i in range(34)).split()
        expected = [("p" if bank=="pma" else "s")
                    for _,_,bank,_,_ in sequence()]
        coded = [tag+g+p[1:]+r.zfill(3)+v[2:].zfill(2)
                 for tag,(g,p,bank,r,v) in zip(expected, sequence())]
        self.assertEqual([t for t in tokens if t[0] in "ps"], coded)

    def test_slots(self):
        body = b"test=demo\0\0".ljust(16379, b"\xff")
        raw = (zlib.crc32(body).to_bytes(4, "little")+b"\1"+body).ljust(65536, b"\xff")
        other = raw[:4]+b"\0"+raw[5:]
        self.assertTrue(compare(raw,other)["same_record_payload"])
        self.assertTrue(slot(other)["crc_valid"])
        self.assertFalse(slot(raw[:10]+b"X"+raw[11:])["crc_valid"])
        with self.assertRaises(ValueError):
            slot(raw[:16384])
