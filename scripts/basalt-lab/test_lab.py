import subprocess
import tempfile
import unittest
from pathlib import Path
import profile_lab as lab


class Lab(unittest.TestCase):
    def test_profile(self):
        raw = lab.encode(lab.read(lab.FACTORY))
        self.assertEqual(raw, lab.FACTORY.read_bytes())
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'bad'
            for bad in (raw[:-1], b'\x02'+raw[1:], raw[:20]+raw[24:28]+raw[24:],
                        raw[:20]+b'\xff\xff'+raw[22:], raw[:-1]+b'\xff'):
                f.write_bytes(bad)
                with self.assertRaises(ValueError):
                    lab.read(f)

    def test_trace(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            trace = root / 'windows'
            header = Path(__file__).with_name('trace.hpp').read_text()
            source = header.replace('/data/windows.txt', str(trace)) + """
int main() {
    int32_t ids[28*8] = {};
    uint8_t kept[] = {1,0};
    for (int l=0;l<28;l++) {
        ids[l*8]=77; ids[l*8+1]=8; ids[l*8+2]=77; ids[l*8+3]=9;
    }
    if (!coder_trace(28,2,2,8,ids,kept,false)) return 1;
    for (int i=0;i<65;i++) if (!coder_trace(28,2,2,8,ids,kept,true)) return 2;
}"""
            exe = root / "probe"
            subprocess.run(['g++','-std=c++20','-x','c++','-','-o',exe],
                           input=source.replace('#pragma once',''), text=True, check=True)
            subprocess.run([exe], env={'BASALT_CODER_TRACE':'1'}, check=True)
            base = lab.read(lab.FACTORY)
            pairs, hist = lab.train(base, trace)
            self.assertEqual(hist['kept'][0][77], 65)
            self.assertEqual(hist['unique'][0][77], 65)
            self.assertEqual(hist['unmarked'][0][9], 65)
            self.assertEqual([p for p in base if p[0]==28], [p for p in pairs if p[0]==28])
            stats = lab.simulate(pairs, trace, [2]*28)
            self.assertEqual(stats['later'], dict(total=84, static=56, lru=56))
            trace.write_text("1 2 2 1 0 42\n")
            with self.assertRaises(ValueError):
                lab.train(base, trace)


if __name__ == '__main__':
    unittest.main()
