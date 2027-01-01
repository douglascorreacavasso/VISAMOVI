"""VISAMOVI R0: offline landmark gestures, no identity or device control."""
from __future__ import annotations
import math, random, re, json, hashlib, os, time, types
from pathlib import Path
SCHEMA="visamovi.pose/1"; PROFILE="visamovi.profile/1"
BODY=(11,12,13,14,15,16,23,24,25,26,27,28)
HAND=(0,5,9,13,17,4,8,12,16,20)
LABELS=("erguer braço","varrer braço","fechar mão","pinça")
COMMANDS=("simular.proxima_pagina","simular.voltar","simular.selecionar","simular.pausar")
VOTRA_PIN="d30e3a4d2589d09fe171da0430300d345425ff6e746987c50c64c44cf0389779"
def need(ok,msg):
    if not ok: raise ValueError(msg)
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def clean_label(s):need(isinstance(s,str) and 1<=len(s)<=50 and not any(ord(c)<32 for c in s),"Rótulo inválido");return s
def digest(o):return hashlib.sha256(json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def point(p):
    need(isinstance(p,list) and len(p)==3 and all(finite(x) for x in p) and all(abs(x)<=10 for x in p[:2]) and 0<=p[2]<=1,"Keypoint inválido")
    return p
def validate(seq):
    need(isinstance(seq,list) and 15<=len(seq)<=220,"Janela fora do limite")
    need(isinstance(seq[0],dict),"Frame inválido");sid=seq[0].get("session_id");need(isinstance(sid,str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}",sid),"Sessão inválida")
    last=None;source=seq[0].get("source")
    for f in seq:
        need(isinstance(f,dict) and set(f)=={"schema","session_id","source","consent","ts","keypoints"} and f.get("schema")==SCHEMA and f.get("session_id")==sid and f.get("consent") is True and f.get("source")==source and source in ("synthetic","offline_authorized"),"Consentimento/sessão/origem ausentes")
        t=f.get("ts");need(finite(t) and t>=0 and (last is None or 0.005<=t-last<=.14),"Timestamp irregular, duplicado ou salto temporal");last=t
        k=f.get("keypoints");need(isinstance(k,list) and len(k)==75 and all(x is None for x in k[:11]),"75 pontos corpo/mãos; pontos faciais devem ser nulos")
        for v in k[11:]:
            if v is not None:point(v)
    need(.7<=seq[-1]["ts"]-seq[0]["ts"]<=5,"Duração incompatível")
    return sid
def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def midpoint(a,b):return ((a[0]+b[0])/2,(a[1]+b[1])/2)
def normalize(seq):
    sid=validate(seq);out=[]
    for f in seq:
        k=f["keypoints"]
        def at(i):
            p=k[i];need(p is not None and p[2]>=.72,"Oclusão ou confiança insuficiente");return p
        hip=midpoint(at(23),at(24));shoulder=midpoint(at(11),at(12));scale=dist(hip,shoulder);need(scale>.04,"Âncora corporal degenerada")
        body=[[(at(i)[0]-hip[0])/scale,(at(i)[1]-hip[1])/scale] for i in BODY]
        hands=[]
        for start in (33,54):
            wrist=at(start);palm=dist(wrist,at(start+9));need(palm>.012,"Escala da mão degenerada")
            hands.append([[(at(start+i)[0]-wrist[0])/palm,(at(start+i)[1]-wrist[1])/palm] for i in HAND])
        out.append({"t":f["ts"],"groups":[body,*hands]})
    return sid,out
def frame_distance(a,b):
    return max(sum(sorted((dist(x,y) for x,y in zip(ag,bg)),reverse=True)[:3])/3 for ag,bg in zip(a,b))
def segment(seq,hold_seconds=.30):
    sid,frames=normalize(seq);ts=[f["t"] for f in frames];g=[f["groups"] for f in frames]
    def average(items):
        return [[[sum(f[i][j][k] for f in items)/len(items) for k in (0,1)] for j in range(len(items[0][i]))] for i in range(3)]
    init=average(g[:5]);end=average(g[-5:])
    away=[frame_distance(f,init) for f in g];settle=[frame_distance(f,end) for f in g]
    moving=[i for i in range(1,len(g)-1) if away[i]>.085 and away[i+1]>.085]
    need(moving,"Repouso, nenhum movimento");a=moving[0]
    last_change=[i for i in range(a,len(g)-1) if settle[i]>.06 and settle[i+1]>.06]
    need(last_change,"Sem variação temporal suficiente");b=last_change[-1]+1
    # activation hold, bounded motion, explicit settling
    head=ts[a-1]-ts[0];tail=ts[-1]-ts[b];need(head>=hold_seconds-1e-8,"Sem pose de ativação estável ≥300 ms")
    need(tail>=.48-1e-8,"Sem pausa final de confirmação de 480 ms")
    need(.28<=ts[b]-ts[a-1]<=2.8,"Movimento rápido/lento incompatível")
    need(max(frame_distance(g[a-1],z) for z in g[a:b+1])>=.16,"Amplitude insuficiente")
    # evenly resample motion between its first and last transitions, without filling occluded points
    sub=g[a-1:b+1];st=ts[a-1:b+1];N=24;res=[]
    for j in range(N):
        t=st[0]+(st[-1]-st[0])*j/(N-1);k=min(range(len(st)),key=lambda i:abs(st[i]-t));res.append(sub[k])
    return {"session_id":sid,"features":res,"hold_seconds":head,"movement_seconds":ts[b]-ts[a-1],"end_ts":ts[-1],"evidence":digest(res)}
def dtw_distance(a,b,max_window=6):
    n,m=len(a),len(b);need(1<=n<=32 and 1<=m<=32,"DTW fora de faixa")
    band=max(max_window,abs(n-m));dp={(0,0):(0.,0)}
    for i in range(1,n+1):
        for j in range(max(1,i-band),min(m,i+band)+1):
            cand=[dp[k] for k in ((i-1,j),(i,j-1),(i-1,j-1)) if k in dp]
            if cand:
                v,steps=min(cand,key=lambda q:q[0]);dp[i,j]=(v+frame_distance(a[i-1],b[j-1]),steps+1)
    total,count=dp[n,m];return total/count
def new_profile():return {"schema":PROFILE,"templates":[],"bindings":{},"revision":0}
def add_example(profile,label,seq):
    clean_label(label);seg=segment(seq);need(len(profile["templates"])<300,"Limite de exemplos")
    need(not any(t["session_id"]==seg["session_id"] or t["evidence"]==seg["evidence"] for t in profile["templates"]),"Sessão/exemplo repetido por inteiro")
    profile["templates"].append({"label":label,"frames":seg["features"],"session_id":seg["session_id"],"version":1,"evidence":seg["evidence"],"movement_seconds":seg["movement_seconds"]});profile["revision"]+=1
    return seg
def validate_profile(p):
    need(isinstance(p,dict) and p.get("schema")==PROFILE and type(p.get("revision")) is int and isinstance(p.get("templates"),list) and len(p["templates"])<=300 and isinstance(p.get("bindings"),dict),"Perfil inválido")
    sessions=set();evidences=set()
    for t in p["templates"]:
        clean_label(t["label"]);sid=t["session_id"];need(isinstance(sid,str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}",sid) and sid not in sessions,"Sessão repetida");sessions.add(sid)
        g=t["frames"];need(isinstance(g,list) and len(g)==24 and t["version"]==1 and t["evidence"]==digest(g) and t["evidence"] not in evidences and finite(t["movement_seconds"]) and .28<=t["movement_seconds"]<=2.8,"Template inválido");evidences.add(t["evidence"])
        for frame in g:
            need(len(frame)==3,"Grupos inválidos")
            for group,n in zip(frame,(len(BODY),len(HAND),len(HAND))):
                need(len(group)==n and all(len(x)==2 and all(finite(v) and abs(v)<=50 for v in x) for x in group),"Feature fora do contrato")
    need(all(k in {t["label"] for t in p["templates"]} and v in COMMANDS for k,v in p["bindings"].items()),"Binding fora do registro")
    return p
def event(reason,seg=None,**kwargs):
    return {"schema":"visamovi.event/1","label":None,"confidence":0.,"margin":0.,"abstain":True,"reason":reason,"session_id":seg["session_id"] if seg else None,"evidence":seg["evidence"] if seg else None,"hold_seconds":seg["hold_seconds"] if seg else 0.,"end_ts":seg["end_ts"] if seg else None,**kwargs}
def classify(profile,seq):
    try:
        validate_profile(profile);seg=segment(seq)
        need(not any(t["session_id"]==seg["session_id"] or t["evidence"]==seg["evidence"] for t in profile["templates"]),"Sessão de treino/replay; avaliação independente exigida")
        labs={}
        for t in profile["templates"]:
            if not .55<=seg["movement_seconds"]/t["movement_seconds"]<=1.8:continue
            d=dtw_distance(t["frames"],seg["features"]);labs.setdefault(t["label"],[]).append(d)
        # at least two independent exemplars and five total registered examples per candidate
        scores=sorted((sum(sorted(v)[:2])/2,k) for k,v in labs.items() if len(v)>=2 and sum(t["label"]==k for t in profile["templates"])>=5)
        need(len(scores)>=2,"Treino insuficiente ou tempo incompatível: duas classes com ≥5 sessões")
        best,label=scores[0];second=scores[1][0];margin=second-best;confidence=max(0.,1-best/.24)
        if best>.085 or margin<.038:return event("Distância ou margem insuficiente",seg,distance=best,margin=margin,confidence=confidence)
        return event("Reconhecimento de fixture/offline; nenhuma ação",seg,label=label,confidence=confidence,margin=margin,abstain=False,distance=best,profile_sha=digest(profile),sequence_sha=digest(seq))
    except (ValueError,KeyError,TypeError,AttributeError,IndexError) as e:return event(str(e))
def bind(profile,label,command):
    need(label in {t["label"] for t in profile["templates"]} and command in COMMANDS,"Somente comando simulado registrado")
    profile["bindings"][label]=command;profile["revision"]+=1
def verify_event(profile,g,seq):
    # A SHA alone is not proof of an authorized landmark sequence. Reclassify
    # the supplied offline window under the current profile and match exactly.
    if not isinstance(g,dict) or g.get("schema")!="visamovi.event/1" or g.get("abstain") is not False or not isinstance(seq,list):return False
    if not all(finite(g.get(k)) for k in ("confidence","margin","hold_seconds","end_ts","distance")):return False
    if not (.64<=g["confidence"]<=1 and .038<=g["margin"] and .299<=g["hold_seconds"] and 0<=g["distance"]<=.085 and g["end_ts"]>=0):return False
    try:
        validate(seq);validate_profile(profile)
        return g.get("profile_sha")==digest(profile) and g.get("sequence_sha")==digest(seq) and classify(profile,seq)==g
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError):return False
def resolve_binding(profile,g,scope="simulation",seq=None):
    if scope!="simulation" or not verify_event(profile,g,seq):return None
    cmd=profile["bindings"].get(g["label"])
    if cmd not in COMMANDS:return None
    return {"command":cmd,"scope":"simulation","executed":False}
class Gate:
    def __init__(self):self.active=False;self.last={};self.seen=set();self.last_global=None;self.armed_profile=None
    def arm(self,consent=False,profile=None):
        self.active=False;self.armed_profile=None
        if consent is True:
            try:validate_profile(profile);self.armed_profile=digest(profile);self.active=True
            except (ValueError,KeyError,TypeError,AttributeError):pass
    def emit(self,profile,g,scope="simulation",now=None,seq=None):
        if scope!="simulation" or not self.active:return {"accepted":False,"reason":"Inativo ou fora de escopo","executed":False}
        try:current=digest(validate_profile(profile))
        except (ValueError,KeyError,TypeError,AttributeError):current=None
        if current!=self.armed_profile:
            self.arm(False);return {"accepted":False,"reason":"Perfil mudou; consentimento de simulação deve ser renovado","executed":False}
        # Missing or fabricated event, NaN, stale profile and revoked source
        # consent all fail closed; no direct event-only acceptance.
        binding=resolve_binding(profile,g,scope,seq)
        if not binding:return {"accepted":False,"reason":"Binding/evento sem prova reproduzível ou confiança insuficiente","executed":False}
        cmd=binding["command"];sid=g["session_id"];ts=g["end_ts"];evidence=g["evidence"];now=time.monotonic() if now is None else now
        if not finite(now) or now<0 or (self.last_global is not None and now-self.last_global<1.2) or evidence in self.seen or (sid in self.last and ts-self.last[sid]<1.2):return {"accepted":False,"reason":"Debounce / cooldown (1,2 s) / replay de conteúdo","executed":False}
        if len(self.seen)>=1000:return {"accepted":False,"reason":"Capacidade de recibos da sessão atingida","executed":False}
        self.seen.add(evidence);self.last[sid]=ts;self.last_global=now
        return {"accepted":True,"command":cmd,"kind":"simulation_only","executed":False,"receipt":digest([sid,evidence,cmd,ts,g["profile_sha"],g["sequence_sha"]])}
def votra_clock():
    p=Path(os.environ.get("LOCALAPPDATA",""))/"Programs"/"VOTRA"/"votra"/"timebase.py"
    try:
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=VOTRA_PIN:return None
        module=types.ModuleType("votra_timebase_verified");exec(compile(raw,str(p),"exec"),module.__dict__)
        return module.FrameClock
    except (OSError,ImportError):return None
def fixture(label,sid,seed=0,variant="normal",n=28):
    rng=random.Random(seed);sx=.95+rng.random()*.15;shift=(rng.uniform(-.04,.04),rng.uniform(-.03,.03));base={11:(.38,.3),12:(.62,.3),13:(.30,.49),14:(.70,.49),15:(.27,.65),16:(.73,.65),23:(.43,.64),24:(.57,.64),25:(.43,.80),26:(.57,.80),27:(.42,.96),28:(.58,.96)}
    head=10;tail=9;N=head+n+tail;clock=votra_clock();clock=clock(file_source=True,fps=25.) if clock else None;seq=[]
    for i in range(N):
        t=max(0.,min(1.,(i-head)/(n-1)));move=math.sin(t*math.pi/2);b=dict(base);r=t
        if label=="erguer braço":b[14]=(.70,.49-.16*move);b[16]=(.73,.65-.57*move)
        elif label=="varrer braço":b[14]=(.70+.06*move,.49-.04*move);b[16]=(.73+.25*move,.65-.05*move)
        elif label=="reverso":b[14]=(.70,.49+.12*move);b[16]=(.73,.65+.25*move)
        elif label=="zigzag":b[16]=(.73+.10*math.sin(t*4*math.pi),.65-.20*math.sin(t*3*math.pi))
        elif label=="ambíguo":b[14]=(.70+.03*move,.49-.10*move);b[16]=(.73+.12*move,.65-.31*move)
        kp=[None]*75
        for j,(x,y) in b.items():kp[j]=[x*sx+shift[0]+rng.uniform(-.0007,.0007),y*sx+shift[1]+rng.uniform(-.0007,.0007),.97]
        for start,wrist in ((33,b[15]),(54,b[16])):
            wx,wy=wrist
            for j in range(21):
                if j==0:x,y=0,0
                else:
                    finger=(j-1)//4;part=(j-1)%4+1;x=(finger-2)*.018;y=-.045-.02*(part-1)
                    if start==54 and label=="fechar mão":y=-.045-.02*(part-1)*(1-.82*move);x*=1-.25*move
                    if start==54 and label=="pinça" and finger in (0,1):x=(1-move)*x+move*(-.029);y=-.045-.02*(part-1)+move*(part-1)*.012
                kp[start+j]=[(wx+x)*sx+shift[0]+rng.uniform(-.00035,.00035),(wy+y)*sx+shift[1]+rng.uniform(-.00035,.00035),.97]
        if variant=="occlusion" and head+3<i<head+10:kp[16]=None
        if variant=="lowconfidence":kp[54][2]=.4
        ts=clock.sample(i,i*.04)[0] if clock else i*.04
        if variant=="timestamp" and i==15:ts=seq[-1]["ts"]
        seq.append({"schema":SCHEMA,"ts":ts,"session_id":sid,"consent":variant!="no-consent","source":"synthetic","keypoints":kp})
    if variant=="no-hold":seq=seq[head:]
    if variant=="no-tail":seq=seq[:-tail]
    if variant=="warp": 
        for f in seq:f["ts"]*=.25
    if variant=="face":seq[0]["keypoints"][0]=[.4,.2,.9]
    return seq
def demo_profile():
    p=new_profile()
    for j,label in enumerate(LABELS):
        for i in range(5):add_example(p,label,fixture(label,f"train-{j}-{i}",seed=j*100+i,n=24+i*2))
        bind(p,label,COMMANDS[j])
    return p
def evaluate(seed_offset=0):
    p=demo_profile();gate=Gate();gate.arm(True,p);tp=fp=fn=abstain=0;times=[];gate_times=[];conf={};rows=[]
    cases=[(label,f"test-{seed_offset}-{j}-{i}",1000+seed_offset+j*100+i,"normal",23+i%10) for j,label in enumerate(LABELS) for i in range(10)]
    cases +=[(label,f"unknown-{seed_offset}-{j}-{i}",3000+seed_offset+j*40+i,variant,28) for j,(label,variant) in enumerate([("repouso","normal"),("reverso","normal"),("zigzag","normal"),("ambíguo","normal"),("erguer braço","occlusion"),("pinça","lowconfidence"),("fechar mão","timestamp"),("varrer braço","no-consent"),("erguer braço","no-hold"),("pinça","no-tail"),("fechar mão","warp"),("erguer braço","face")]) for i in range(4)]
    for index,(label,sid,seed,var,n) in enumerate(cases):
        truth=label if sid.startswith("test-") else "unknown";t=time.perf_counter();seq=fixture(label,sid,seed,var,n);g=classify(p,seq);times.append((time.perf_counter()-t)*1000);gt=time.perf_counter();a=gate.emit(p,g,now=index*2.0,seq=seq);gate_times.append((time.perf_counter()-gt)*1000);pred=g["label"] if a["accepted"] else "abstain";conf.setdefault(truth,{});conf[truth][pred]=conf[truth].get(pred,0)+1
        if pred=="abstain":abstain+=1;fn+=truth!="unknown"
        elif pred==truth:tp+=1
        else:fp+=1;fn+=truth!="unknown"
        rows.append({"session":sid,"expected":truth,"predicted":pred,"reason":g["reason"],"executed":a["executed"]})
    return {"sessions":len(cases),"train_sessions":20,"known":40,"unknown":48,"tp":tp,"fp":fp,"fn":fn,"precision":tp/max(1,tp+fp),"recall":tp/max(1,tp+fn),"abstention":abstain/len(cases),"false_action_fixture":sum(r["expected"]=="unknown" and r["predicted"]!="abstain" for r in rows),"physical_actions":sum(r["executed"] for r in rows),"p95_ms":sorted(times)[math.ceil(.95*len(times))-1],"gate_p95_ms":sorted(gate_times)[math.ceil(.95*len(gate_times))-1],"latency_scope":"p95_ms = classifier; gate_p95_ms = replay/binding guard, offline fixture; no device latency","confusion":conf,"rows":rows}
