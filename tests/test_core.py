import tempfile
import unittest
from pathlib import Path
from aae.core import normalize, json_load
from aae.render import markdown, html_report, write_report

ROOT=Path(__file__).resolve().parents[1]
class CoreTests(unittest.TestCase):
    def test_adc(self):
        path=ROOT/"examples/synthetic-trace.jsonl"
        b=normalize(path,"adc","synthetic fixture","demo","public",True)
        self.assertEqual(len(b["events"]),7)
        self.assertEqual(b["events"][0]["clock"]["native_value"],0)
        self.assertEqual(b,normalize(path,"adc","synthetic fixture","demo","public",True))
        self.assertIn("~~~mermaid",markdown(b))
        self.assertIn("SYNTHETIC DEMO",markdown(b))
        self.assertNotIn("__AAE_PAYLOAD__",html_report(b))
        with tempfile.TemporaryDirectory() as d:
            write_report(b,d)
            self.assertTrue((Path(d)/"manifest.json").is_file())
            with self.assertRaises(ValueError): write_report(b,d)
    def test_duplicate(self):
        with self.assertRaises(ValueError): json_load(b'{"x":1,"x":2}')
    def test_aggregate_reject(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"input.json";p.write_text('{"schema":"aae.aggregate/1","approved_for_publication":false,"metrics":[]}')
            with self.assertRaises(ValueError): normalize(p,"mgav.aggregate","fixture","demo")
    def test_html_escape(self):
        b=normalize(ROOT/"examples/synthetic-trace.jsonl","adc","</script><script>bad()","demo")
        self.assertNotIn("</script><script>bad()",html_report(b))
if __name__=="__main__": unittest.main()
