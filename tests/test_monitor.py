import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from monitor import decode
class TestMonitor(unittest.TestCase):
    def test_captured_online_frame(self):
        p=bytes.fromhex('be 7a 41 b0 00 01 cc 5b 00 05 1a 11 01 00 00 00 01 00 1b bc 09 60 60 23 fe')
        self.assertEqual(sum(p[:23])%256,p[23])
        d=decode(p)
        self.assertEqual(d['status'],'REDE')
        self.assertAlmostEqual(d['vin'],119.2)
        self.assertAlmostEqual(d['vout'],118.1)
        self.assertAlmostEqual(d['vbat'],27.34)
        self.assertAlmostEqual(d['watts'],60.3)
        self.assertEqual(d['charge'],100)
if __name__=='__main__': unittest.main()
