#!/bin/zsh
set -eo pipefail
cd "${0:A:h}/.."
CHROME='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
D="$(mktemp -d "${TMPDIR:-/tmp}/kh-views.XXXXXXX")"
trap '[[ "${D:t}" == kh-views.??????? ]] && rm -rf -- "$D"' EXIT
P=.venv/bin/python
if (( $# == 0 )); then set -- outputs/九鏡修訂對照.html; fi
"$P" - "$1" "$D" <<'PY'
import sys,base64,io,json,re
from pathlib import Path
from PIL import Image
page=Path(sys.argv[1]).read_text()
items=json.loads(re.search('const shots=(.+?),q=s=>',page).group(1))
assert [e['f'] for e in items]==[97,274,435,627,804,922,1052,1205,1377]
for item in items:
    for k in ('orig','revised'):
        with Image.open(io.BytesIO(base64.b64decode(item[k].split(',')[1]))) as im:
            assert im.size==(1920,1080)
            im.verify()
print('18 matched JPEGs 1920 x 1080')
instrument="""
for(let i=0;i<9;i++){
 document.querySelectorAll('nav button')[i].click();
 if(!q('#clock').textContent.includes(shots[i].f+' 格')||q('#old').src!==shots[i].orig||q('#new').src!==shots[i].revised)throw Error('pair');
}
for(const x of [0,50,100]){
 q('[data-cut="'+x+'"]').click();
 if(+slider.value!==x||q('#split').hidden!==(x!==50))throw Error('mode');
}
slider.value=36;slider.dispatchEvent(new Event('input'));
if(board.style.getPropertyValue('--pos')!=='36%')throw Error('slider');
cut(50);select(3);
if(document.documentElement.scrollWidth>innerWidth)throw Error('overflow');
document.documentElement.setAttribute('data-test','passed');
"""
(Path(sys.argv[2])/'test.html').write_text(page.replace('</script>',instrument+'</script>'))
import html
inside=html.escape((Path(sys.argv[2])/'test.html').read_text(),quote=True)
(Path(sys.argv[2])/'narrow.html').write_text('''<!doctype html><meta charset="utf-8"><style>*{border:0;margin:0}</style><iframe width="390" height="844" srcdoc="'''+inside+'''" onload="if(this.contentDocument?.documentElement.getAttribute('data-test')==='passed' && this.contentWindow.innerWidth===390)document.documentElement.setAttribute('data-test','passed')"></iframe>''')
PY
mkdir -p previews
for size in 1360,1024 390,844; do
 target=test
 if [[ $size = 390,844 ]]; then target=narrow; fi
 "$CHROME" --headless --disable-gpu --disable-background-networking --no-first-run --no-default-browser-check --user-data-dir="$D/profile" --window-size="$size" --screenshot="$D/viewer-$size.png" --dump-dom "file://$D/$target.html" > "$D/dump" 2> "$D/stderr"
 grep -q 'data-test="passed"' "$D/dump"
 test -s "$D/viewer-$size.png"
 mv "$D/viewer-$size.png" "previews/viewer-$size.png"
 echo "PASS $size 9 frame pairs, 3 modes, range and captions"
done
