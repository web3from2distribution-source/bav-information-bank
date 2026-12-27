import unittest,sys; sys.path.insert(0,"src")
from bavib.content_ui import *
from decimal import Decimal
class T(unittest.TestCase):
 def test_chunk_resume(self):
  u=Upload("a","f",CHUNK+1); self.assertEqual(u.missing(),[0,1]); u.put(0,b"x"); self.assertEqual(u.resume_token()["missing"],[1]); u.put(1,b"y"); self.assertTrue(u.complete())
 def test_permit_sim_quote(self):
  p=SharingPermit("o","r","f",9999999999,1); self.assertFalse(p.use(1)["signature_exposed"])
  self.assertRaises(PermissionError,lambda:p.use(1)); self.assertEqual(storage_quote(10),Decimal("4.5")); self.assertFalse(enrollment_gate(False)["can_create_vault"])
 def test_quote_uses_annual_ruling_and_minimum(self):
  self.assertEqual(storage_quote("1.001"),Decimal("0.45045"))
  self.assertEqual(storage_quote("0.0001"),Decimal("0.01"))
  self.assertRaises(ValueError,lambda:storage_quote(10,years=2))
if __name__=="__main__": unittest.main()
