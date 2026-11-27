import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from monitor import decode, valid_frame, PROFILES, decode_nut, nut_values, nut_target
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

    def frame(self, model, flags=8, relay=0):
        p=bytearray(25)
        p[0],p[1],p[2],p[3],p[5],p[6],p[7],p[20],p[24]=model,122,65,176,10,relay,91,flags,254
        p[23]=sum(p[:23])%256
        return p

    def test_2200_models(self):
        for model, vin, vout, vbat in ((183,118.4,221.2,27.36),(191,96.4,142.0,27.30)):
            with self.subTest(model=model):
                d=decode(self.frame(model))
                self.assertEqual(d['nominal_va'],2200)
                self.assertEqual(d['model_id'],model)
                self.assertAlmostEqual(d['vin'],vin,delta=.1)
                self.assertAlmostEqual(d['vout'],vout,delta=.1)
                self.assertAlmostEqual(d['vbat'],vbat,delta=.02)
                self.assertAlmostEqual(d['load'],d['va']/2200*100,delta=.06)

    def test_battery_and_charging(self):
        for model in PROFILES:
            d=decode(self.frame(model,40))
            self.assertEqual(d['status'],'BATERIA')
            self.assertGreater(d['vout'],0)
            self.assertLessEqual(decode(self.frame(model,10))['charge'],decode(self.frame(model,8))['charge'])

    def test_output_off(self):
        for model in PROFILES:
            d=decode(self.frame(model,0))
            self.assertEqual((d['vout'],d['watts'],d['load']),(0,0,0))

    def test_input_voltage_flag(self):
        self.assertNotEqual(decode(self.frame(191,8))['vin'],decode(self.frame(191,9))['vin'])

    def test_bad_frames(self):
        p=self.frame(192)
        self.assertFalse(valid_frame(p))
        with self.assertRaises(ValueError): decode(p)
        p=self.frame(183)
        p[2]^=1
        self.assertFalse(valid_frame(p))
        self.assertFalse(valid_frame(b''))

class TestNUT(unittest.TestCase):
    def test_online(self):
        d=decode_nut(nut_values('ups.status: OL CHRG\nups.mfr: Eaton\nups.power.nominal: 1000\nups.power: 250\nups.realpower: 150\nbattery.charge: 97\n'))
        self.assertEqual((d['status'],d['manufacturer'],d['nominal_va'],d['load'],d['watts'],d['charge']),('REDE','Eaton',1000,25,150,97))
    def test_missing(self):
        d=decode_nut({'ups.status':'OB LB','ups.load':'12','battery.charge':'nan'})
        self.assertEqual(d['status'],'BATERIA')
        self.assertIsNone(d['charge'])
        self.assertIsNone(d['watts'])
        self.assertEqual(d['load'],12)
    def test_offline(self):
        self.assertEqual(decode_nut({'ups.status':'OFF'}),{'status':'OFFLINE'})
    def test_target(self):
        self.assertEqual(nut_target({'ups':'ups@localhost'}),'ups@localhost')
        with self.assertRaises(RuntimeError): nut_target({'ups':'-l'})

if __name__=='__main__': unittest.main()
