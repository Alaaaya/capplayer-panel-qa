#!/usr/bin/env python3
"""Bounded private range transfer, no URLs or credentials in logs."""
import concurrent.futures,hashlib,os,pathlib,re,urllib.request,time
url=os.environ["APK_URL"];token=os.environ["APK_TOKEN"];digest=os.environ["EXPECTED_SHA"]
assert url.startswith("https://") and re.fullmatch("[a-f0-9]{64}",digest)
size=int(os.environ.get("EXPECTED_SIZE","102973632"))
assert 1000000 <= size <= 150000000
parts=16
def download(i):
    first=size*i//parts;last=size*(i+1)//parts-1
    request=urllib.request.Request(url,headers={"Authorization":"Bearer "+token,"Range":f"bytes={first}-{last}","User-Agent":"curl/8.5.0"})
    target=pathlib.Path(os.environ.get("OUTPUT_FILE","/tmp/qa.apk")+f".part.{i}")
    with urllib.request.urlopen(request,timeout=900) as response,target.open("wb") as output:
        assert response.status==206 and response.headers.get("Content-Range")==f"bytes {first}-{last}/{size}"
        while True:
            block=response.read(262144)
            if not block:break
            output.write(block)
    assert target.stat().st_size==last-first+1
    print(f"Verified transfer part {i+1}/{parts}",flush=True)
    return target
start=time.monotonic()
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
    paths=list(executor.map(download,range(parts)))
actual=hashlib.sha256()
with open(os.environ.get("OUTPUT_FILE","/tmp/qa.apk"),"wb") as output:
    for p in paths:
        with p.open("rb") as source:
            while True:
                block=source.read(1048576)
                if not block:break
                output.write(block);actual.update(block)
assert actual.hexdigest()==digest,"Input checksum differs"
print("PASS private input digest, elapsed seconds",round(time.monotonic()-start))
