import unittest, io, types
from datetime import date
import stat
import win10_dashboard as w10

class Win10(unittest.TestCase):
    def test_comparison(self):
        before={"schema":1,"os":"Windows","release":"<script>","build":"123","edition":None,"architecture":"amd64","logical_cpus":8}
        after=dict(before,logical_cpus=16)
        page=w10.render(before,after)
        self.assertIn('class="changed"',page)
        self.assertIn('&lt;script&gt;',page)
        self.assertNotIn('<script>',page)
        self.assertIn('Content-Security-Policy',page)
        self.assertIn('href="data:image/svg+xml;base64,',page)
    def test_invalid_report(self):
        with self.assertRaises(ValueError):
            w10.render({})

if __name__=='__main__':
    unittest.main()
