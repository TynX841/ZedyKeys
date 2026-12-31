import os,sys,struct,time,ctypes as C,subprocess,hashlib,random,argparse
from pathlib import Path
import numpy as np
from engine import Sound,DEFAULT_FONT,switch_font,ROOT
from main import read_config,FILE
parser=argparse.ArgumentParser()
parser.add_argument('folder',type=Path)
parser.add_argument('--stress',action='store_true')
parser.add_argument('--buffers',action='store_true')
parser.add_argument('--font',type=Path)
parser.add_argument('--case',choices='live soft hard chord dense repeat low-on low-bypass tiny release stress'.split())
args=parser.parse_args()
if args.buffers and (args.case or args.stress):parser.error('Use --buffers separately')
out=args.folder;out.mkdir(parents=True,exist_ok=False)
try:cfg=read_config(FILE)
except FileNotFoundError:cfg=dict(volume=53)
font=args.font or Path(cfg.get('font') or DEFAULT_FONT)
print('font',font.name,'config',{k:v for k,v in cfg.items() if k in ('volume','limiter','normalize','room_mix','chorus','velocity_ceiling','bass','mid','treble','brightness','audio_buffer')},flush=True)
for command in (['dpkg-query','-W','zedykeys'],['pactl','list','short','sinks']):
 try:print(subprocess.run(command,capture_output=True,text=True,timeout=3).stdout,flush=True)
 except (OSError,subprocess.TimeoutExpired):pass
print('SHA256',hashlib.sha256((ROOT/'libzedy_audio.so').read_bytes()).hexdigest())
def wav(path,x):
 b=x.astype('<f4').tobytes()
 path.write_bytes(struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',36+len(b),b'WAVE',b'fmt ',16,3,2,48000,384000,8,32,b'data',len(b))+b)
def test(case):
 conf=cfg.copy()
 if case.startswith('low'):conf.update(volume=12,normalize=False)
 s=Sound(True,conf)
 if case!='live' and font!=DEFAULT_FONT:switch_font(s,font)
 L=s.lib;P=C.c_void_p;I=C.c_int;U=C.c_uint64
 for name,res,types in [('zk_capture',I,[P,I]),('zk_read',I,[P,P]),('zk_lost',I,[P]),('zk_frame',U,[P]),('zk_event_at',I,[P,U,I,I,I,I]),('zk_stop',None,[P])]:
  f=getattr(L,name);f.restype=res;f.argtypes=types
 if L.zk_capture(s.s,int(case=='low-bypass')):raise RuntimeError('capture unavailable')
 events=[]
 def note(t,k,v,d,ch=16):
  events.extend([(t,0,ch,k,v),(t+d,1,ch,k,0)])
 duration=2
 if case=='live':duration=30
 elif case=='dense':
  events.append((0,2,16,64,127));events.append((0,2,17,64,127))
  for j in range(128):note(0,21+j%88,127,2400,16+j//88)
  for ch in [16,17]:events.append((48000,2,ch,64,0))
 elif case in ('chord','low-on','low-bypass'):
  for k in (36,43,48,52,55,60,64,67,72,76):note(0,k,127,24000)
 elif case=='repeat':
  for j in range(40):note(j*1440,60,127,960)
 elif case=='tiny':note(0,60,110,0)
 elif case=='release':
  duration=6
  for i,k in enumerate([21,60,84]):note(i*96000,k,105,4800)
 elif case=='stress':
  duration=600;rng=random.Random(741)
  for j in range(600*32):
   t=j*1500
   if j%32==0:events.append((t,2,16,64,127 if j//32%4!=3 else 0))
   for k in rng.sample(range(21,109),3):note(t,k,rng.randrange(80,128),960)
 else:note(0,60,35 if case=='soft' else 127,24000)
 events.sort(key=lambda e:e[0])
 buf=C.create_string_buffer(32+2048*40)
 if case=='live':
  import main
  import tempfile,json
  tmp=tempfile.TemporaryDirectory()
  main.FILE=Path(tmp.name)/"settings.json"
  main.FILE.write_text(json.dumps({**main.DEFAULT,**cfg,"hide_font_warning":True,"font":str(font) if font!=DEFAULT_FONT else ""}))
  app=main.QApplication([sys.argv[0]])
  app.setApplicationName('ZedyKeys');app.setStyle('Fusion')
  def live_sound(test,config):
   s.test=False
   if not s.start_driver():raise RuntimeError('No SDL output')
   return s
  main.Sound=live_sound
  piano=main.Piano()
  if not piano.audio:raise RuntimeError('No live audio')
  if piano.font_error:raise RuntimeError('Selected SoundFont failed')
  piano.show()
  print('Recording 30 seconds. Play MIDI now.',flush=True)
 elif not s.start_driver():raise RuntimeError('No SDL output')
 for path in Path('/proc/asound').glob('card*/pcm*p/sub*/hw_params'):
  try:
   params=path.read_text().strip()
   if params!='closed':print(path,params.replace('\n',' '),flush=True)
  except OSError:pass
 base=L.zk_frame(s.s)+8192;end=base+duration*48000
 index=0;pages=[];times=[];deadline=time.monotonic()+duration*2+10;last=0
 peak=bad=clips=0
 try:
  while last<end:
   if case=='live':
    app.processEvents()
    if not s.s:break
   frame=L.zk_frame(s.s)
   while index<len(events) and events[index][0]+base<frame+48000:
    t,*values=events[index]
    if L.zk_event_at(s.s,base+t,*values):raise RuntimeError('queue failure')
    index+=1
   while L.zk_read(s.s,buf):
    ts,ns,f,n,voices=struct.unpack_from('<QQQII',buf);last=f+n
    if last<=base:continue
    a=np.frombuffer(buf,dtype='<f4',count=n*10,offset=32).reshape(n,10)[max(0,base-f):min(n,end-f)]
    if not len(a):continue
    times.append((ts,ns,f,n,voices,len(a)))
    if case!='stress':pages.append(a.copy())
    else:
     b=a[:,8:];peak=max(peak,float(np.max(np.abs(b))));bad+=int((~np.isfinite(b)).sum());clips+=int((np.abs(b)>=1).sum())
    if last>=end:break
   if time.monotonic()>deadline:raise RuntimeError('callback timeout')
   time.sleep(.003)
 finally:
  lost=-1
  if s.s:
   L.zk_stop(s.s);lost=L.zk_lost(s.s)
   if case=='live':piano.close()
   else:s.close()
 if len(times)<2:raise RuntimeError('No complete capture')
 t=np.array(times);budget=t[:,3]*1e9/48000
 print(case,'frames',t[:,5].sum(),'max_us',t[:,1].max()/1000,'late',sum(t[:,1]>budget),'gap>1.5x',sum(np.diff(t[:,0])>1.5*budget[:-1]),'lost',lost,'voices',t[:,4].max(),flush=True)
 np.savetxt(out/(case+'.csv'),t,fmt='%d',delimiter=',',header='ns,render_ns,frame,count,voices,captured')
 if case=='stress':
  print('stress peak',peak,'nonfinite',bad,'clips',clips,flush=True)
  if lost or t[:,5].sum()!=duration*48000 or peak>10**(-1/20) or bad or clips or any(t[:,1]>budget):
   raise RuntimeError('stress measurement failed or incomplete')
  return
 data=np.concatenate(pages);edges=np.cumsum(t[:-1,5])-1
 for i,name in enumerate(('voice','mix','effects','limiter','device')):
  x=data[:,2*i:2*i+2];diff=np.abs(np.diff(x,axis=0))
  wav(out/(case+'-'+name+'.wav'),x)
  print(case,name,'%.8f'%np.max(np.abs(x)),(np.abs(x)>=1).sum(),(~np.isfinite(x)).sum(),(diff>.1).sum(),'%.8f'%diff.max(),(diff[edges]>.1).sum(),'%.8f'%diff[edges].max(),flush=True)
 if not np.array_equal(data[:,6:8],data[:,8:10],equal_nan=True):print('FAIL device mismatch')
 if lost or t[:,5].sum()!=duration*48000:print('INCOMPLETE capture',case)
 return data[:,8:10]
print('case stage peak clips nonfinite jumps>.1 maxJump boundaryJumps>.1 maxBoundary')
if args.buffers:
 root=out
 for profile,frames in [(2,512),(1,256),(0,128)]:
  cfg['audio_buffer']=profile
  out=root/str(frames);out.mkdir()
  test('dense')
  rows=np.loadtxt(out/'dense.csv',delimiter=',',ndmin=2)
  ms=rows[:,1]/1e6
  print('BUFFER',frames,'budget_ms %.3f median_ms %.3f p95_ms %.3f worst_ms %.3f late %d gaps %d'%(
      frames/48,np.median(ms),np.percentile(ms,95),ms.max(),sum(ms>rows[:,3]/48),
      sum(np.diff(rows[:,0])>1.5*rows[:-1,3]*1e9/48000)),flush=True)
 sys.exit(0)
cases=[args.case] if args.case else (['stress'] if args.stress else ['soft','hard','chord','dense','repeat','low-on','low-bypass','tiny','release'])
result={case:test(case) for case in cases}
if 'low-on' in result and 'low-bypass' in result:print('low bypass max difference',np.abs(result['low-on']-result['low-bypass']).max())
