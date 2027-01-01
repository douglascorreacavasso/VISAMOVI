"""Bench of synthetic nonhuman markers: no external media or gesture integration."""
import cv2, numpy as np, json, hashlib, math, types, tempfile
from pathlib import Path
import os
ROOT=Path(__file__).parent
PINS={'timebase.py':'d30e3a4d2589d09fe171da0430300d345425ff6e746987c50c64c44cf0389779','rastreio3d.py':'02c464f8cc5d874a654b2d17e79879b83e528165d90aa3a7cffc2b00a78d048a'}
def sha(raw): return hashlib.sha256(raw).hexdigest()
def load_native(name):
    p=Path(os.environ['LOCALAPPDATA'])/'Programs'/'VOTRA'/'votra'/name
    raw=p.read_bytes()
    if sha(raw)!=PINS[name]: raise ValueError('provider pin mismatch')
    m=types.ModuleType('verified_'+name[:-3]); exec(compile(raw,str(p),'exec'),m.__dict__); return m
def scene(frame,prev):
    # synthetic orange square against a neutral matte; never a general person detector.
    h,s,v=cv2.split(cv2.cvtColor(frame,cv2.COLOR_BGR2HSV))
    mask=((h>=5)&(h<=25)&(s>160)&(v>140)).astype('uint8')
    n,labels,stats,centers=cv2.connectedComponentsWithStats(mask)
    boxes=[]
    for x,y,w,ht,a in stats[1:]:
        if 12<=w<=24 and 12<=ht<=24 and .65*w*ht<=a<=w*ht:
            boxes.append({'bbox_px':[int(x),int(y),int(w),int(ht)],'label':'synthetic_marker'})
    # scene change evidence is independently observed, based on full-frame contrast.
    cut=prev is not None and float(np.mean(cv2.absdiff(frame,prev)))>35.
    return boxes,cut
def make_fixture(path,fps=25):
    w=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),fps,(160,120))
    if not w.isOpened(): raise RuntimeError('codec unavailable')
    expected=[]
    try:
        for i in range(48):
            cut=i>=30
            frame=np.full((120,160,3), 110 if cut else 25,dtype=np.uint8)
            center=None
            if i not in range(12,16) and i not in range(23,30) and i not in range(41,48):
                x=25+2*i if not cut else 38+2*(i-30)
                y=42 if not cut else 78
                cv2.rectangle(frame,(x-8,y-8),(x+7,y+7),(0,140,255),-1)
                center=[x,y]
            expected.append(center)
            w.write(frame)
    finally:w.release()
    return expected,sha(path.read_bytes())
def evaluate_fixture(path,expected,expected_sha,declared,frames=None):
    # private QA entry only: caller constructs and pins its own synthetic fixture.
    if not path.is_file() or not 12<=path.stat().st_size<=2_000_000:raise ValueError('fixture size')
    raw=path.read_bytes()
    if raw[:4]!=b'RIFF' or raw[8:12]!=b'AVI ' or int.from_bytes(raw[4:8],'little')+8!=len(raw):raise ValueError('AVI container')
    if sha(raw)!=expected_sha:raise ValueError('fixture digest')
    if len(expected)!=48 or declared not in (25.,30.):raise ValueError('fixture bound')
    track_cls=load_native('rastreio3d.py').SpatialTracker
    clock_cls=load_native('timebase.py').FrameClock
    c=cv2.VideoCapture(str(path)); rows=[]; prev=None; epoch=0
    try:
        fps=c.get(cv2.CAP_PROP_FPS)
        if not 1<=fps<=60 or int(c.get(cv2.CAP_PROP_FRAME_WIDTH))!=160 or int(c.get(cv2.CAP_PROP_FRAME_HEIGHT))!=120 or int(c.get(cv2.CAP_PROP_FRAME_COUNT))!=48 or int(c.get(cv2.CAP_PROP_FOURCC))!=cv2.VideoWriter_fourcc(*'MJPG'):raise ValueError('metadata outside fixture contract')
        consistent=math.isfinite(fps) and fps>0 and abs(fps-declared)<.01
        clock=clock_cls(file_source=True,fps=fps if consistent else 0)
        tracker=track_cls(max_gap=.3 if consistent else 3,gate_px=35.)
        for i in range(len(expected)):
            ok,f=c.read()
            if not ok or f.shape!=(120,160,3):raise ValueError('short decode')
            if frames is not None: frames.append(cv2.cvtColor(f,cv2.COLOR_BGR2RGB).tobytes())
            boxes,cut=scene(f,prev)
            if cut:
                epoch+=1;tracker=track_cls(max_gap=.3 if consistent else 3,gate_px=35.)
            t,source=clock.sample(i,float(i))
            # Native API accepts photo observations; use synthetic decoded stills as
            # controlled provider test only, never call these physical observations.
            tr=tracker.update({'source':'photo','mode':'synthetic_fixture_not_metric','regions':boxes},t)
            annotated=clock.annotate({'tracks':tr},t,source,float(i))
            rows.append({'i':i,'epoch':epoch,'cut':cut,'source':'synthetic_decoded_frame','timing':source,
                         'time_unit':annotated['tracking_time_unit'],'tracks':tr,
                         'association_only':True,'physical':False,'gesture':None,'action':False})
            prev=f
        if c.read()[0]:raise ValueError('unexpected extra frame')
    finally:c.release()
    return rows,consistent
def qa():
    checks={}
    with tempfile.TemporaryDirectory(prefix='visamovi-synthetic-') as tmp:
        p=Path(tmp)/'own_synthetic.avi'; expected,digest=make_fixture(p)
        rows,consistent=evaluate_fixture(p,expected,digest,25.)
        checks['decoded_48']=len(rows)==48 and consistent
        errors=[math.dist(row['tracks'][0]['center_px'],want) for row,want in zip(rows,expected) if want and len(row['tracks'])==1]
        checks['all_visible_and_absent']=all(len(r['tracks'])==int(w is not None) for r,w in zip(rows,expected))
        checks['center_reprojection_error']=len(errors)==sum(x is not None for x in expected) and max(errors)<1.5
        checks['occlusion_no_prediction']=all(not rows[i]['tracks'] for i in range(12,16))
        checks['short_gap_association_only']=rows[11]['tracks'][0]['track_id']==rows[16]['tracks'][0]['track_id']
        checks['cuts_separate_epoch']=rows[30]['cut'] and rows[30]['epoch']==1 and sum(r['cut'] for r in rows)==1
        checks['speed_nominal_px_s']=abs(rows[3]['tracks'][0]['velocity_px_s'][0]-50)<10
        checks['no_metric_identity_actions']=all(not r['physical'] and not r['action'] and r['gesture'] is None and all(t['center_xyz_m'] is None and t['speed_m_s'] is None for t in r['tracks']) for r in rows)
        mismatch,consistent=evaluate_fixture(p,expected,digest,30.)
        checks['fps_discrepancy_no_speed']=not consistent and all(r['time_unit']=='frame' and all(t['velocity_px_s'] is None for t in r['tracks']) for r in mismatch)
        checks['persistent_source_sha']=sha(p.read_bytes())==digest
        try:evaluate_fixture(p,expected,'0'*64,25.)
        except ValueError:checks['invalid_digest_refused']=True
        if not all(checks.values()):raise AssertionError(checks)
        return {'schema':'visamovi.synthetic-video-bench/1','checks':checks,'fps_actual':25,'fps_mismatch':30,'frames':48,'visible':len(errors),'absent':48-len(errors),'max_reprojection_px':max(errors),'mean_reprojection_px':sum(errors)/len(errors),'native_pins':PINS,'video_sha256':digest,'rows':rows,'synthetic_only':True,'physical_actions':0,'human_landmarks':False,'video_retained':False}
if __name__=='__main__':
    r=qa()
    (ROOT/'QA-VIDEO.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
