"""Encode only actual live camera samples, verify each against the native state recording."""
import argparse,gzip,hashlib,json,math,subprocess,tarfile
from contextlib import ExitStack
from pathlib import Path
from PIL import Image
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(directory,recording,out,member=None,expected_sha=None):
    root=Path(directory)
    captures=[json.loads(v) for v in (root/'frames.jsonl').read_text().splitlines()]
    wanted={row['simulation_t'] for row in captures}
    raw={}
    # Authenticate the complete original compressed native recording first.
    # For wins this is the exact member of the verified official tar, not a
    # separately replayed state stream or reconstructed sequence.
    with ExitStack() as stack:
        if member:
            archive=stack.enter_context(tarfile.open(recording,'r'))
            compressed=stack.enter_context(archive.extractfile(member))
        else:
            compressed=stack.enter_context(Path(recording).open('rb'))
        original_sha=hashlib.file_digest(compressed,'sha256').hexdigest()
    if expected_sha:assert original_sha==expected_sha,(original_sha,expected_sha)
    with ExitStack() as stack:
        if member:
            archive=stack.enter_context(tarfile.open(recording,'r'))
            compressed=stack.enter_context(archive.extractfile(member))
        else:
            compressed=stack.enter_context(Path(recording).open('rb'))
        f=stack.enter_context(gzip.open(compressed,'rt'))
        for x in f:
            s=json.loads(x);t=s['t']
            if t not in wanted:continue
            key=(t,sha(json.dumps(s['soft_nodes'],sort_keys=True).encode()))
            raw.setdefault(key,set()).add((s['benchmark_score'],tuple(sorted(s['held']))))
    assert len(captures)>50 and captures[0]['simulation_t']==0
    for row in captures:
        path=root/row['frame'];assert sha(path.read_bytes())==row['composed_sha256']
        assert Image.open(path).size==(1280,720)
        matched=raw[(row['simulation_t'],row['soft_mesh_sha256'])]
        assert (row['score'],tuple(row['held'])) in matched
    assert 'trial_end' in captures[-1]['events']
    rate=max(2,math.ceil(captures[-1]['simulation_t']/230))
    lines=['ffconcat version 1.0']
    for i,row in enumerate(captures):
        path=(root/row['frame']).resolve()
        assert "'" not in str(path)
        lines.append(f"file '{path}'")
        duration=max(.041667,(captures[i+1]['simulation_t']-row['simulation_t'])/rate) if i+1<len(captures) else 1.5
        lines.append(f'duration {duration:.7f}')
    lines.append(f"file '{(root/captures[-1]['frame']).resolve()}'")
    manifest=root/'concat.ffconcat';manifest.write_text('\n'.join(lines)+'\n')
    subprocess.run(['ffmpeg','-v','error','-y','-safe','0','-f','concat','-i',str(manifest),'-vf',f"fps=24,drawtext=text='PLAYBACK {rate}x':fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:x=1100:y=5:fontsize=14:fontcolor=white",
                    '-c:v','libx264','-pix_fmt','yuv420p','-threads','1','-preset','veryfast','-crf','23',
                    '-movflags','+faststart',str(out)],check=True)
    prob=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=width,height,codec_name','-show_entries','format=duration','-of','json',str(out)]))
    assert prob['streams'][0]['width']==1280 and prob['streams'][0]['height']==720
    assert float(prob['format']['duration'])<300,prob
    return {'samples_matched_native_mesh_and_score':len(captures),'simulation_seconds':captures[-1]['simulation_t'],
            'terminal_score':captures[-1]['score'],'terminal_completed':captures[-1]['completed'],'replay_rate':rate,
            'video_sha256':sha(Path(out).read_bytes()),'ffprobe':prob,'source_recording_sha256':original_sha,'source_recording_member':member,'live_capture_frame_manifest_sha256':sha((root/'frames.jsonl').read_bytes())}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('frames');p.add_argument('recording');p.add_argument('out');p.add_argument('--member');p.add_argument('--sha');a=p.parse_args()
    print(json.dumps(encode(a.frames,a.recording,a.out,a.member,a.sha),indent=2))
