#!/usr/bin/env python3
"""Self-owned, loopback-only Xtream fixture. Never contacts a provider."""
import hashlib,http.server,json,pathlib,re,secrets,subprocess,time,urllib.parse
def create_server(root,expires=None):
 root=pathlib.Path(root);root.mkdir(exist_ok=True)
 username=secrets.token_hex(16);password=secrets.token_hex(24)
 expires=int(expires or time.time()+2400)
 class Handler(http.server.BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def reply(self,status,body,kind='application/json',extra=None,head=False):
   self.send_response(status);self.send_header('Content-Type',kind)
   self.send_header('Content-Length',str(len(body)))
   for k,v in (extra or {}).items():self.send_header(k,v)
   self.end_headers()
   if not head:self.wfile.write(body)
  def do_HEAD(self):self.serve(True)
  def do_GET(self):self.serve(False)
  def serve(self,head):
   parsed=urllib.parse.urlsplit(self.path)
   args=urllib.parse.parse_qs(parsed.query)
   action=args.get('action',[''])[0]
   is_api=parsed.path=='/player_api.php'
   valid_api=is_api and args.get('username')==[username] and args.get('password')==[password]
   valid_media=parsed.path in ('/live/'+username+'/'+password+'/1.ts','/live/'+username+'/'+password+'/1.mp4')
   if time.time()>=expires or not (valid_api or valid_media):
    self.reply(403,b'{}',head=head);return
   with (root/'requests.private.jsonl').open('a') as f:
    f.write(json.dumps({'path':'player_api.php' if is_api else 'colorbars.mp4','action':action if is_api else '', 'range':self.headers.get('Range')})+'\n')
   if is_api:
    catalog={
     'get_live_categories':[{'category_id':'1','category_name':'Owned QA','parent_id':0}],
     'get_live_streams':[{'num':1,'name':'Alaa QA Colorbars','stream_type':'live','stream_id':1,'stream_icon':'','epg_channel_id':'qa.colorbars','added':str(int(time.time())),'category_id':'1','custom_sid':'','tv_archive':0,'direct_source':'','tv_archive_duration':0}],
     'get_vod_categories':[],'get_vod_streams':[],'get_series_categories':[],'get_series':[],
     'get_short_epg':{'epg_listings':[]},'get_simple_data_table':{'epg_listings':[]}}
    if not action:
     result={'user_info':{'username':username,'password':password,'message':'Self-owned isolated QA','auth':1,'status':'Active','exp_date':str(expires),'is_trial':'1','active_cons':'0','created_at':str(expires-2400),'max_connections':'1','allowed_output_formats':['ts','mp4']},'server_info':{'url':'10.0.2.2','port':str(self.server.server_port),'https_port':'','server_protocol':'http','rtmp_port':'','timezone':'UTC','timestamp_now':int(time.time()),'time_now':time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime())}}
    elif action in catalog:result=catalog[action]
    else:self.reply(404,b'{}',head=head);return
    self.reply(200,json.dumps(result).encode(),head=head);return
   data=(root/'colorbars.mp4').read_bytes()
   headers={'Accept-Ranges':'bytes'};status=200
   value=self.headers.get('Range')
   if value:
    match=re.fullmatch(r'bytes=(\d+)-(\d*)',value)
    if not match:self.reply(416,b'',extra={'Content-Range':'bytes */'+str(len(data))},head=head);return
    start=int(match[1]);end=min(int(match[2]) if match[2] else len(data)-1,len(data)-1)
    if start> end:self.reply(416,b'',extra={'Content-Range':'bytes */'+str(len(data))},head=head);return
    headers['Content-Range']='bytes '+str(start)+'-'+str(end)+'/'+str(len(data));data=data[start:end+1];status=206
   try:self.reply(status,data,'video/mp4',headers,head)
   except (BrokenPipeError,ConnectionResetError):pass
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
 server.daemon_threads=True
 contract={'server':'http://10.0.2.2:'+str(server.server_port),'username':username,'password':password}
 return server,contract
def main():
 root=pathlib.Path('/tmp/capplayer-media42');root.mkdir(exist_ok=True)
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-f','lavfi','-i','smptebars=size=640x360:rate=25','-f','lavfi','-i','sine=frequency=523:sample_rate=44100','-t','180','-vf',r"drawtext=text='QA %{pts\:hms}':x=20:y=300:fontsize=26:fontcolor=white:box=1:boxcolor=black",'-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-b:v','180k','-c:a','aac','-b:a','48k','-movflags','+faststart',str(root/'colorbars.mp4')],check=True)
 server,contract=create_server(root)
 endpoint=root/'endpoint.private.json'
 endpoint.write_text(json.dumps({**contract,'sha256':hashlib.sha256((root/'colorbars.mp4').read_bytes()).hexdigest()}));endpoint.chmod(0o600)
 print('PASS original generated colorbars/tone with isolated owned Xtream API',flush=True)
 server.serve_forever()
if __name__=='__main__':main()
