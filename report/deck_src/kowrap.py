"""한글이 단어 중간에서 줄바꿈되지 않게: 슬라이드의 모든 문단에 eaLnBrk="0" 을 넣음."""
import re
import shutil
import sys
import zipfile

src = sys.argv[1]
tmp = src + ".tmp"
pat_ppr = re.compile(r"<a:pPr(?![^>]*eaLnBrk)(?=[\s/>])")
pat_p = re.compile(r"<a:p>(?!<a:pPr)")
n = 0
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if re.match(r"ppt/(slides|slideLayouts|slideMasters)/[^/]+\.xml$", item.filename):
            x = data.decode("utf-8")
            x, a = pat_ppr.subn('<a:pPr eaLnBrk="0"', x)
            x, b = pat_p.subn('<a:p><a:pPr eaLnBrk="0"/>', x)
            x, c = re.subn(r'lang="en-US"', 'lang="ko-KR" altLang="en-US"', x)
            n += a + b + c
            data = x.encode("utf-8")
        zout.writestr(item, data)
shutil.move(tmp, src)
print("paragraphs", n)
