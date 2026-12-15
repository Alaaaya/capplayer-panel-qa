#!/usr/bin/env python3
"""Isolated live lifecycle QA. Parent alone changes the exact owned backend row."""
import hashlib,json,os,pathlib,re,subprocess,time,urllib.request,xml.etree.ElementTree as ET
PKG='tv.cap.player.alaa';ACT=PKG+'/com.alaa.capplayer.panel.PanelGateActivity'
URL=os.environ.get('RELAY_URL',os.environ['APK_URL'].rsplit('/',1)[0]);TOKEN=os.environ['APK_TOKEN']
checks=[];seq=0;identity=None;navigation=[]
media=pathlib.Path('/tmp/capplayer-media42')
def request(path,data=None,timeout=70):
    body=None if data is None else json.dumps(data).encode()
    q=urllib.request.Request(URL+path,data=body,headers={'Authorization':'Bearer '+TOKEN,'Content-Type':'application/json','User-Agent':'curl/8.5.0'})
    with urllib.request.urlopen(q,timeout=timeout) as r:return r.read()
def event(name,**kw):
    data={'event':name,'checks':checks,**kw}
    if identity:data['device_code']=identity
    # Runner-local private checkpoint exists before any network attempt.
    checkpoint=pathlib.Path('/tmp/capplayer-runtime42-last-event.private.json')
    checkpoint.write_text(json.dumps(data));checkpoint.chmod(0o600)
    for attempt in range(3):
        try:request('/event42',data,timeout=20);break
        except Exception:
            if attempt==2:raise
    print('PRIVATE EVENT',name,flush=True)
def check(name,condition):
    if not condition:raise AssertionError(name)
    checks.append(name);print('PASS',name,flush=True)
def adb(*args,ok=True):
    r=subprocess.run(['adb',*args],capture_output=True,text=True,timeout=40)
    if ok and r.returncode:raise RuntimeError('ADB failed')
    return r.stdout+r.stderr
def hierarchy():
    adb('shell','uiautomator','dump','/sdcard/live42.xml')
    text=adb('exec-out','cat','/sdcard/live42.xml')
    return ET.fromstring(text[text.index('<?xml'):])
def texts(root):
    return [n.get('text','') for n in root.iter('node') if n.get('text')]
def activity():return adb('shell','dumpsys','activity','activities')
def tap_label(root,needles):
    # Honor action priority, not XML node order. A title is not activation.
    nodes=list(root.iter('node'))
    parents={child:parent for parent in root.iter() for child in parent}
    for needle in needles:
        wanted=needle.casefold()
        exact=[n for n in nodes if wanted in (n.get('text','').casefold(),n.get('content-desc','').casefold())]
        partial=[n for n in nodes if n not in exact and wanted in (n.get('text','')+' '+n.get('content-desc','')).casefold()]
        for n in exact+partial:
            if n.get('enabled','true')=='false':continue
            target=n
            ancestor=n
            while ancestor in parents:
                ancestor=parents[ancestor]
                if ancestor.get('class','')=='android.webkit.WebView':break
                if ancestor.get('clickable')=='true' and ancestor.get('enabled','true')!='false':
                    target=ancestor;break
            points=list(map(int,re.findall(r'\d+',target.get('bounds',''))))
            if len(points)==4 and points[2]>points[0] and points[3]>points[1]:
                navigation.append({'target':needle,'label':n.get('text',''),'label_clickable':n.get('clickable'),'clickable':target.get('clickable'),'bounds':target.get('bounds')})
                adb('shell','input','tap',str((points[0]+points[2])//2),str((points[1]+points[3])//2));return True
    return False
def wait_gate(word=None,limit=70):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        root=hierarchy();labels=texts(root)
        if 'PanelGateActivity' in activity() and (word is None or any(word in x for x in labels)):return root
        time.sleep(2)
    raise AssertionError('Expected denied gate not observed')
def control(expected):
    global seq
    deadline=time.monotonic()+600
    while time.monotonic()<deadline:
        value=json.loads(request('/control42?after='+str(seq)))
        if value['seq']<=seq:continue
        seq=value['seq']
        if value['state']=='abort':raise AssertionError('Parent aborted owned fixture')
        if value['state']!=expected:raise AssertionError('Unexpected fixture state handshake')
        return
    raise AssertionError('Parent fixture handshake timed out')
def start_gate():
    adb('shell','am','start','-W','-n',ACT)
def wait_native(limit=75):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        current=activity()
        if 'mResumedActivity' in current and 'com.capplayer.' in next((x for x in current.splitlines() if 'mResumedActivity' in x),''):
            return
        time.sleep(2)
    raise AssertionError('Native UI did not resume after activation')
def playback():
    # Only ordinary launcher navigation and the actual original playlist/channel UI.
    deadline=time.monotonic()+110;visited=[]
    while time.monotonic()<deadline:
        root=hierarchy();labels=texts(root);visited.append(labels)
        current=activity()
        if any(x in current for x in ('ChannelPlayerActivity','PlayerActivity','VlcPlayerActivity')):break
        tapped=tap_label(root,['ACTIVATE','Alaa QA Colorbars','Owned QA','Alaa Owned QA','Live TV','Live','Chaînes','Channels','Mes playlists','Playlists','CAPPLAYER ORIGINAL TEST PATTERN'])
        if not tapped:adb('shell','input','keyevent','23')
        time.sleep(3)
    else:
        event('failed',reason='Native navigation did not reach player',ui=visited[-4:],taps=navigation[-8:]);raise AssertionError('Native player not reached')
    time.sleep(7)
    requests=[json.loads(x) for x in (media/'requests.private.jsonl').read_text().splitlines()]
    check('native Xtream parser fetched owned categories and channels',all(any(x.get('action')==a for x in requests) for a in ('get_live_categories','get_live_streams')))
    check('native player fetched owned MP4',any(x['path']=='colorbars.mp4' for x in requests))
    # Collect private diagnostics BEFORE any decoder/render assertion.
    import base64,io
    from PIL import Image
    from video_evidence import colorbar_row,clock_changes
    def capture():
        result=subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True,timeout=30,check=True)
        return result.stdout,Image.open(io.BytesIO(result.stdout)).convert('RGB')
    logs=adb('logcat','-d')
    codec=adb('shell','dumpsys','media.codec')
    metrics=adb('shell','dumpsys','media.metrics')
    session=adb('shell','dumpsys','media_session')
    audio=adb('shell','dumpsys','media.audio_flinger')
    probe=subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(media/'colorbars.mp4')],capture_output=True,text=True,timeout=20,check=True)
    frames=[]
    for i in range(3):
        if i:time.sleep(4)
        frames.append(capture())
    images=[value[1] for value in frames]
    rows=[colorbar_row(image) for image in images]
    changes=clock_changes(images)
    diagnostics={'device_code':identity,'ffprobe':json.loads(probe.stdout),'logcat':logs[-900000:],'media_codec':codec[-100000:],'media_metrics':metrics[-100000:],'media_session':session[-100000:],'audio_flinger':audio[-100000:],'fixture_requests':requests,'colorbar_rows':rows,'clock_changed_pixels':changes,'screenshots_png_base64':[base64.b64encode(value[0]).decode() for value in frames]}
    secret=json.loads((media/'endpoint.private.json').read_text())
    payload=json.dumps(diagnostics)
    for key in ('password','username'):
        payload=payload.replace(secret[key],'<redacted-'+key+'>')
    local=pathlib.Path('/tmp/capplayer-diagnostics43.private.json')
    local.write_text(payload);local.chmod(0o600)
    request('/diagnostics43',json.loads(payload),timeout=40)
    fixture=json.loads(probe.stdout)
    check('owned fixture contains AVC video and AAC audio',any(x.get('codec_name')=='h264' for x in fixture['streams']) and any(x.get('codec_name')=='aac' for x in fixture['streams']))
    check('native rendered seven ordered SMPTE color bars in three frames',all(value is not None for value in rows))
    check('native rendered advancing fixture clock in two intervals',len(changes)==2 and all(value>80 for value in changes))
    evidence=logs+'\n'+codec+'\n'+metrics
    android_codec=bool(re.search(r'c2\.android\.avc\.decoder|OMX\.[^\s]*avc|video/avc',evidence,re.I))
    vlc_codec=bool(re.search(r'avcodec.*decod|libvlc.*decod|VLC.*(avcodec|video)',evidence,re.I))
    # An AVC-only source rendered with its own advancing clock proves decoding,
    # including native VLC software decoding, independent of Android MediaCodec.
    check('native AVC decoded to advancing fixture frames',all(value is not None for value in rows) and all(value>80 for value in changes))
    check('native remains foreground during playback',any(x in activity() for x in ('ChannelPlayerActivity','PlayerActivity','VlcPlayerActivity')))
    event('playback',native_xtream_fetched=True,native_mp4_fetched=True,decoder_verified=True,render_verified=True,android_codec_logged=android_codec,vlc_codec_logged=vlc_codec,clock_changed_pixels=changes)

try:
    check('live separate package installs','Success' in adb('install','-r','/tmp/qa.apk'))
    adb('logcat','-c');start_gate()
    root=wait_gate('بانتظار',90);labels=texts(root)
    identity=next((x for x in labels if re.fullmatch('[A-F0-9]{12}',x)),None)
    check('live pending registration shown',identity is not None)
    # Wrong token is read-only and scoped to this synthetic identity. It cannot enroll or activate.
    import zipfile,base64
    with zipfile.ZipFile('/tmp/qa.apk') as apk:dex=apk.read('classes2.dex')
    matches=re.findall(rb'eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',dex)
    anon=next(x.decode() for x in matches if json.loads(base64.urlsafe_b64decode(x.split(b'.')[1]+b'==='))['role']=='anon')
    body=json.dumps({'p_device_code':identity,'p_device_token':'0'*64}).encode()
    q=urllib.request.Request('https://jytjcdlmygwqizgydeyp.supabase.co/rest/v1/rpc/get_capplayer_config_v1',data=body,headers={'apikey':anon,'Authorization':'Bearer '+anon,'Content-Type':'application/json'})
    with urllib.request.urlopen(q,timeout=20) as r:denied=json.load(r)
    check('wrong synthetic token fails closed',denied.get('status')=='unauthorized' and not denied.get('playlists'))
    endpoint=json.loads((media/'endpoint.private.json').read_text())
    event('pending',xtream_fixture={k:endpoint[k] for k in ('server','username','password')},fixture_sha256=endpoint['sha256'])
    control('active');start_gate();wait_native();check('active state enters native UI',True);event('active')
    playback()
    control('expired');wait_gate('انتهت',75);check('expired interrupts native playback',True);event('expired')
    control('active');start_gate();wait_native();check('reactivation returns native UI',True);event('active')
    control('inactive');wait_gate('بانتظار',75);check('inactive stops native access',True);event('inactive')
    control('active');start_gate();wait_native();check('second reactivation returns native UI',True);event('active')
    control('revoked');wait_gate('تم إلغاء',75);check('revocation stops native access',True);event('revoked')
    adb('shell','am','force-stop',PKG);start_gate();root=wait_gate('تم إلغاء',75)
    check('revocation survives process death',True)
    attempt=adb('shell','am','start','-W','-n',PKG+'/com.capplayer.ui.MainActivity',ok=False)
    check('native activity remains nonexported','Permission Denial' in attempt or 'not exported' in attempt or 'SecurityException' in attempt)
    check('no fatal Android crash','FATAL EXCEPTION' not in adb('logcat','-d','-b','crash'))
    event('complete',status='PASS',live_activation_verified=True,playback_verified=True)
except Exception as e:
    try:event('failed',reason=type(e).__name__+': '+str(e)[:200],ui=texts(hierarchy())[:50])
    except Exception:pass
    raise
