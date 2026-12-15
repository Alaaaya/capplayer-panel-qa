"""Offline navigation regression, never imports or starts device QA."""
import ast,pathlib,re,unittest,xml.etree.ElementTree as ET
class NativeActionTest(unittest.TestCase):
    def test_title_before_clickable_activate(self):
        self.check_action(False)
    def test_activate_text_uses_clickable_ancestor(self):
        self.check_action(True)
    def check_action(self,nested):
        source=pathlib.Path(__file__).with_name('verify_live.py').read_text()
        function=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='tap_label')
        calls=[]
        env={'re':re,'navigation':[],'adb':lambda *args:calls.append(args)}
        exec(compile(ast.Module(body=[function],type_ignores=[]),'<isolated-navigation>','exec'),env)
        button='<node text="ACTIVATE" clickable="true" bounds="[0,30][100,50]"/>'
        if nested:button='<node class="android.widget.Button" clickable="true" bounds="[0,30][100,50]"><node text="ACTIVATE" clickable="false" bounds="[0,31][100,39]"/></node>'
        root=ET.fromstring('<hierarchy><node text="CAPPLAYER ORIGINAL TEST PATTERN" clickable="false" bounds="[0,0][100,20]"/>'+button+'</hierarchy>')
        self.assertTrue(env['tap_label'](root,['ACTIVATE','CAPPLAYER ORIGINAL TEST PATTERN']))
        self.assertEqual(calls[0][-2:],('50','40'))
        self.assertEqual(env['navigation'][0]['clickable'],'true')
        self.assertEqual(env['navigation'][0]['target'],'ACTIVATE')
if __name__=='__main__':unittest.main()
