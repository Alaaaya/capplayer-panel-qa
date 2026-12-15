#!/usr/bin/env python3
"""Self-generated, isolated emulator-only media, never a provider entitlement."""
import hashlib,http.server,json,pathlib,secrets,subprocess,threading
root=pathlib.Path('/tmp/capplayer-media42');root.mkdir(exist_ok=True)
token=secrets.token_hex(24)
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-f','lavfi','-i','smptebars=size=640x360:rate=25','-f','lavfi','-i','sine=frequency=523:sample_rate=44100','-t','180','-vf',r"drawtext=text='QA %{pts\:hms}':x=20:y=300:fontsize=26:fontcolor=white:box=1:boxcolor=black",'-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-b:v','180k','-c:a','aac','-b:a','48k','-movflags','+faststart',str(root/'colorbars.mp4')],check=True)
class Handler(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def log_message(self,*a):pass
 def do_GET(self):
  path=self.path
  if path not in ['/'+token+'/fixture.m3u','/'+token+'/colorbars.mp4']:self.send_error(404);return
  name=path.rsplit('/',1)[-1]
  with (root/'requests.private.jsonl').open('a') as f:f.write(json.dumps({'path':name,'range':self.headers.get('Range')})+'\n')
  self.path='/'+name
  super().do_GET()
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
url='http://10.0.2.2:'+str(server.server_port)+'/'+token
(root/'fixture.m3u').write_text('#EXTM3U\n#EXTINF:-1 tvg-id="qa.colorbars" group-title="Owned QA",Alaa QA Colorbars\n'+url+'/colorbars.mp4\n')
(root/'endpoint.private.json').write_text(json.dumps({'m3u_url':url+'/fixture.m3u','sha256':hashlib.sha256((root/'colorbars.mp4').read_bytes()).hexdigest()}))
print('PASS original generated colorbars/tone fixture bound only to runner loopback',flush=True)
server.serve_forever()
