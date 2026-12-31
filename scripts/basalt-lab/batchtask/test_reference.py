import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import reference_window as w


class Reference(unittest.TestCase):
    def test_log(self):
        rows = ['done pp=100/3c 0.3s tg=100 100.0t/s ttft=0.4s',
                'done pp=210/1c 0.1s tg=50 50.0t/s ttft=0.2s']
        result = w.aggregate('\n'.join(rows))
        self.assertEqual(result['decode_tps'],75)
        self.assertEqual(result['requests'],2)
        self.assertEqual(w.aggregate('')['requests'],0)

    def test_recover(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'armed.json').write_text(json.dumps(dict(identity={},start=0)))
            (root/'key').touch()
            with (patch.object(w,'own',return_value='owned'), patch.object(w,'cmd') as cmd,
                  patch.object(w,'production',return_value={}), patch.object(w,'api'),
                  patch.object(w,'vacant',return_value=True)):
                w.recover(root)
                w.recover(root)
                self.assertEqual([x.args for x in cmd.call_args_list],[
                    ('docker','rm','-f','owned'),('sudo','-n','systemctl','start',w.UNIT)])
                self.assertFalse((root/'key').exists())

    def test_restore_even_when_cleanup_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'armed.json').write_text('{}')
            with patch.object(w,'own',side_effect=RuntimeError), patch.object(w,'cmd') as cmd:
                with self.assertRaises(RuntimeError):
                    w.recover(root)
                self.assertEqual(cmd.call_args.args,('sudo','-n','systemctl','start',w.UNIT))
                self.assertFalse((root/'restored.json').exists())
