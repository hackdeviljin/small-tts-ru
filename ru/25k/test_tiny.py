import ast,unittest,wave,tempfile,os
from pathlib import Path
import tts_ru as t

class Tiny(unittest.TestCase):
    def test_single_file(self):
        src=Path(t.__file__).read_bytes()
        self.assertLessEqual(len(src),25000)
        self.assertFalse(any(isinstance(i,(ast.Import,ast.ImportFrom)) for i in ast.walk(ast.parse(src))))
        self.assertGreater(len(t.lex),167)
    def test_text(self):
        self.assertNotEqual(t.read('за́мок'),t.read('замо́к'))
        self.assertNotEqual(t.read('угол'),t.read('уголь'))
        self.assertEqual(list(t.phrases('12')),list(t.phrases('один два')))
        with self.assertRaises(ValueError):t.speak('...')
    def test_voice(self):
        a=t.speak('Привет!')
        self.assertEqual(a,t.speak('ПРИВЕТ!'))
        self.assertGreater(len(set(a)),100)
        self.assertLess(len(t.speak('Привет!',speed=1.5)),len(a))
        self.assertNotEqual(a,t.speak('Привет!',pitch=1.2))
        old=os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d)
                with wave.open(t.save(a)) as w:
                    self.assertEqual((w.getframerate(),w.getsampwidth(),w.getnchannels()),(16000,2,1))
                    self.assertEqual(w.readframes(w.getnframes()),a)
                self.assertEqual(t.save(a),'voice1.wav')
            finally:os.chdir(old)
if __name__=='__main__':unittest.main()



