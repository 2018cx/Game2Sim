"""Independent native playback evidence validation, no rendering and no score simulation."""
from pathlib import Path
import argparse,hashlib,json,gzip,subprocess,re,math
p=argparse.ArgumentParser();p.add_argument('--record',required=True);p.add_argument('--video',required=True);p.add_argument('--renderer',required=True);p.add_argument('--record-sha',required=True);p.add_argument('--condition',choices=['win','lose'],required=True);p.add_argument('--out',required=True);a=p.parse_args()
raw=Path(a.record);video=Path(a.video);renderer=Path(a.renderer);manifest_file=video.with_suffix('.frames.json');marker=video.with_suffix('.render.done');
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
assert sha(raw)==a.record_sha and marker.read_text().strip()==sha(raw)+' '+sha(renderer)
manifest=json.loads(manifest_file.read_text());assert manifest and manifest[0]['t']==0 and manifest[0]['video_first_frame']==0
want_terminal='round_complete' if a.condition=='win' else 'urgent_customer_left'
assert want_terminal in manifest[-1]['events'] and manifest[-1]['playback_speed']==0
# The named Stretch native D435i head delivers a rotated portrait view.
# Its actual documented agent-facing nav camera is the 16:9 native main view;
# the other two embodiments use their native head. Bind to the exact pinned
# renderer code (already SHA-verified against the marker), not an unconstrained
# manifest label. The actual wrist RGB inset is still mandatory on all three.
render_source=renderer.read_text()
native_main=re.findall(r'scene=m\.image\("(nav|head)",WIDTH,HEIGHT\)',render_source)
declared_main=re.findall(r'"main_camera":"(nav|head)"',render_source)
assert len(native_main)==len(declared_main)==1 and native_main==declared_main,(native_main,declared_main)
expected_main=native_main[0]
cursor=0;hexre=re.compile(r'^[0-9a-f]{64}$');by_time={}
for i,m in enumerate(manifest):
 assert m['video_first_frame']==cursor and m['seed']==0 and m['camera']=='wrist' and m['main_camera']==expected_main and m['main_resolution']==[1280,720]
 assert m['physics_step']==round(m['t']/.008) and m['frame_count']>=1
 for key in ('source_rgb_sha256','pre_encode_inset_rgb_sha256','main_pre_hud_rgb_sha256'):assert hexre.match(m[key])
 if i+1<len(manifest):
  nxt=manifest[i+1];rate=round((nxt['t']-m['t'])/(.048*m['frame_count']),2);assert rate==m['playback_speed'] and nxt['t']>=m['t']
 cursor+=m['frame_count'];by_time[m['t']]=m['events']
critical={'shelf_stocked','checkout_scanned','card_terminal_pressed','checkout_paid',want_terminal,'action'};seen=set();actual_actions=set();terminal=None;expected_end_score=948 if a.condition=='win' else 0
with gzip.open(raw,'rt') as f:
 for line in f:
  row=json.loads(line);events=[e['event'] for e in row['events']];required=critical.intersection(events)
  if required:assert row['t'] in by_time and required.issubset(set(by_time[row['t']])),(row['t'],required)
  if any(e['event']=='action' for e in row['events']):actual_actions.update(e.get('action') for e in row['events'] if e['event']=='action')
  if want_terminal in events:terminal=row;break
assert terminal and terminal['t']==manifest[-1]['t'] and terminal['score_cents']==expected_end_score
ff=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name,width,height,pix_fmt,avg_frame_rate,nb_frames:format=duration','-of','json',str(video)],text=True));x=ff['streams'][0];dur=float(ff['format']['duration'])
assert x['codec_name']=='h264' and (x['width'],x['height'])==(1280,720) and x['pix_fmt']=='yuv420p' and int(x['nb_frames'])==cursor and 0<dur<=300
assert abs(dur-cursor*6/125)<.1
out={'record_sha256':sha(raw),'video_sha256':sha(video),'renderer_sha256':sha(renderer),'per_frame_manifest_sha256':sha(manifest_file),'actual_terminal':want_terminal,'actual_terminal_sim_s':terminal['t'],'actual_end_receipts_cents':terminal['score_cents'],'video_frames':cursor,'video_duration_s':dur,'sampled_native_state_count':len(manifest),'all_critical_raw_events_present':True,'all_actual_action_kinds':sorted(actual_actions),'native_source_pixels_hash_per_frame':True,'actual_native_main_camera':expected_main,'actual_native_inset_camera':'wrist','ffprobe':ff}
Path(a.out).write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
