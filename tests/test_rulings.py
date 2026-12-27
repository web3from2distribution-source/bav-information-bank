import sys,unittest;sys.path.insert(0,"src")
from bavib.rulings import *
class T(unittest.TestCase):
 def test_all(self):
  i=Identity();self.assertFalse(i.can_create_vault());i.enroll()
  [i.add_slot(k,"Body" if k<2 else "Device","c"+str(k)) for k in range(21)]
  self.assertEqual(normal_recovery(i,[(k,True,True,True,k==0) for k in range(7)]),2)
  self.assertEqual(quote_micro_usd(1000000000),450000)
  self.assertTrue(override_ready(0,72*3600,"s","v",2,id_grade="override_grade"));self.assertFalse(override_ready(0,72*3600,"s","v",2,id_grade="context_only_weak_enrollment"))
if __name__=="__main__":unittest.main()
