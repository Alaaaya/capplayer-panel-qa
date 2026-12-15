#!/usr/bin/env python3
"""Private-input-only build. No signing material is accepted by this job."""
import hashlib,json,os,pathlib,re,shutil,subprocess,tarfile,urllib.request,zipfile
R=pathlib.Path('/tmp/live42');R.mkdir()
def run(args,**kw):return subprocess.check_output(args,stderr=subprocess.STDOUT,text=True,**kw)
u=os.environ['APK_URL'].rsplit('/',1)[0]
req=urllib.request.Request(u+'/bundle',headers={'Authorization':'Bearer '+os.environ['APK_TOKEN'],'User-Agent':'curl/8.5.0'})
bundle=R/'input.tar.gz'
with urllib.request.urlopen(req,timeout=900) as f,bundle.open('wb') as out:shutil.copyfileobj(f,out)
assert hashlib.file_digest(bundle.open('rb'),'sha256').hexdigest()==os.environ['BUNDLE_SHA']
with tarfile.open(bundle) as t:
    for m in t.getmembers():
        assert not m.issym() and not m.islnk() and not m.name.startswith('/') and '..' not in pathlib.PurePosixPath(m.name).parts
    t.extractall(R,filter='data')
config=json.loads((R/'live.public.json').read_text())
assert config['base'].startswith('https://') and config['anon'] and 'service_role' not in config['anon']
env=os.environ.copy();env.update(PANEL_BASE_URL=config['base'],PANEL_ANON_KEY=config['anon'],JSON_JAR=str(R/'json.jar'))
sdk=pathlib.Path(env['ANDROID_HOME']);env['ANDROID_SDK_ROOT']=str(sdk)
bt=sdk/'build-tools/36.0.0'
assert (sdk/'platforms/android-36/android.jar').is_file() and (bt/'d8').is_file()
out=run(['sh','tools/check-core.sh'],cwd=R,env=env)
assert 'PASS' in out
print('PASS actual original-ABI Java compile and core tests')
dex=R/'dex';dex.mkdir()
classes=[str(p) for p in (R/'build-core/com/alaa/capplayer/panel').rglob('*.class') if 'Test' not in p.name]
run([str(bt/'d8'),'--min-api','23','--lib',str(sdk/'platforms/android-36/android.jar'),'--classpath',str(R/'build-native/original.jar'),'--output',str(dex),*classes])
decoded=R/'decoded'
run(['java','-Xmx768m','-jar',str(R/'apktool.jar'),'d','-s','/tmp/qa.apk','-o',str(decoded)])
yml=decoded/'apktool.yml';s=yml.read_text()
s=re.sub(r'versionCode: \d+','versionCode: 42',s)
s=re.sub(r'versionName: [^\n]+','versionName: 3.0.0-panel.live42',s)
yml.write_text(s)
shutil.copyfile(dex/'classes.dex',decoded/'classes2.dex')
unaligned=R/'unaligned.apk';target=R/'live42-unsigned.apk'
run(['java','-Xmx768m','-jar',str(R/'apktool.jar'),'b',str(decoded),'-o',str(unaligned)])
run([str(bt/'zipalign'),'-f','-P','16','4',str(unaligned),str(target)])
run([str(bt/'zipalign'),'-c','-P','16','4',str(target)])
def resources(p):
    return dict(re.findall(r'resource (0x[0-9a-f]+) [^:\s]+:([^\s:]+)',run([str(bt/'aapt'),'dump','resources',str(p)])))
before=resources('/tmp/qa.apk');after=resources(target)
assert before==after and len(before)==7852
with zipfile.ZipFile('/tmp/qa.apk') as a,zipfile.ZipFile(target) as b:
    assert a.read('classes.dex')==b.read('classes.dex')
    native=[n for n in a.namelist() if n.startswith('lib/') and not n.endswith('/')]
    assert len(native)==16 and all(a.read(n)==b.read(n) for n in native)
    assert b.read('classes2.dex')==(dex/'classes.dex').read_bytes()
    assert b'https://panel.invalid' not in b.read('classes2.dex')
    assert b'offline-compile-only' not in b.read('classes2.dex')
    assert config['base'].encode() in b.read('classes2.dex') and config['anon'].encode() in b.read('classes2.dex')
badging=run([str(bt/'aapt'),'dump','badging',str(target)])
assert "name='tv.cap.player.alaa'" in badging and "versionCode='42'" in badging and "versionName='3.0.0-panel.live42'" in badging and "sdkVersion:'23'" in badging
assert "launchable-activity: name='com.alaa.capplayer.panel.PanelGateActivity'" in badging
manifest=run([str(bt/'aapt'),'dump','xmltree',str(target),'AndroidManifest.xml'])
# The source manifest is unchanged by this build; only own-code DEX and version differ.
assert (decoded/'AndroidManifest.xml').read_text().count('android:exported="false"')>=4
assert 'android:allowBackup="false"' in (decoded/'AndroidManifest.xml').read_text()
digest=hashlib.file_digest(target.open('rb'),'sha256').hexdigest()
print('PASS live-only config, native DEX identical, 7852 resource IDs, 16 native libraries, package/version/launcher/minSDK, zipalign16KiB')
print('UNSIGNED SHA256',digest,'BYTES',target.stat().st_size)
# Fixed, authenticated, bounded private receiver. No GitHub artifact or public upload.
subprocess.run(['curl','--fail','--silent','--show-error','--max-time','900','-X','PUT','-H','Authorization: Bearer '+os.environ['APK_TOKEN'],'--upload-file',str(target),u+'/upload42'],check=True)
print('PASS private unsigned candidate transfer. Signing and runtime acceptance remain separate gates.')
