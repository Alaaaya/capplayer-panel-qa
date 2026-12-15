import json,os,pathlib,tempfile,threading,unittest,urllib.error,urllib.parse,urllib.request
PRIVATE_TMP=pathlib.Path(os.environ.get("CAPPLAYER_QA_TMPDIR","/dev/shm/capplayer-xtream-temp"));PRIVATE_TMP.mkdir(mode=0o700,exist_ok=True)
from make_fixture import create_server
class OwnedFixtureTest(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(dir=PRIVATE_TMP);self.root=pathlib.Path(self.temp.name);(self.root/'colorbars.mp4').write_bytes(b'owned-media-0123456789')
  self.server,self.contract=create_server(self.root)
  self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
  self.base='http://127.0.0.1:'+str(self.server.server_port)
  self.query=urllib.parse.urlencode({k:self.contract[k] for k in ('username','password')})
 def tearDown(self):
  self.server.shutdown();self.server.server_close();self.temp.cleanup()
 def get(self,path,headers=None):
  with urllib.request.urlopen(urllib.request.Request(self.base+path,headers=headers or {})) as r:return r.status,r.read(),dict(r.headers)
 def test_native_api_and_media(self):
  status,body,_=self.get('/player_api.php?'+self.query)
  self.assertEqual(json.loads(body)['user_info']['auth'],1)
  for action in ('get_live_categories','get_live_streams'):
   status,body,_=self.get('/player_api.php?'+self.query+'&action='+action);self.assertEqual(len(json.loads(body)),1)
  for action in ('get_vod_categories','get_vod_streams','get_series_categories','get_series'):
   _,body,_=self.get('/player_api.php?'+self.query+'&action='+action);self.assertEqual(json.loads(body),[])
  path='/live/'+self.contract['username']+'/'+self.contract['password']+'/1.ts'
  status,body,headers=self.get(path,{'Range':'bytes=2-6'})
  self.assertEqual(status,206);self.assertEqual(body,b'ned-m');self.assertEqual(headers['Content-Range'],'bytes 2-6/22')
  status,body,_=self.get(path);self.assertEqual(body,(self.root/'colorbars.mp4').read_bytes())
  log=(self.root/'requests.private.jsonl').read_text()
  self.assertNotIn(self.contract['password'],log);self.assertNotIn(self.contract['username'],log)
 def test_wrong_auth_and_traversal_denied(self):
  for path in ('/player_api.php?username=wrong&password=wrong','/colorbars.mp4','/../endpoint.private.json','/live/a/b/1.ts'):
   with self.assertRaises(urllib.error.HTTPError) as caught:self.get(path)
   self.assertEqual(caught.exception.code,403)
 def test_contract_and_bind(self):
  self.assertEqual(self.server.server_address[0],'127.0.0.1')
  self.assertRegex(self.contract['server'],r'^http://10\.0\.2\.2:\d+$')
  for name in ('username','password'):self.assertRegex(self.contract[name],r'^[A-Za-z0-9_-]{8,128}$')
if __name__=='__main__':unittest.main()
