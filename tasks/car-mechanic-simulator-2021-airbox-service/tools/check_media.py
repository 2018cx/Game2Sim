'''Independent still and decoded-video/API inset fidelity check. No trial altered.'''
import base64, hashlib, io, json, math, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.workshop import Workshop
import numpy as np
from PIL import Image, ImageOps
base=Path(__file__).resolve().parents[1]/'evidence'
manifest=json.loads((base/'model-camera-manifest.json').read_text())
for view,tag in [('wrist','model-facing'),('overview','model-overview')]:
    raw=(base/f'{tag}.jpg').read_bytes(); im=Image.open(io.BytesIO(raw)).convert('RGB');png=Image.open(base/f'{tag}.png').convert('RGB')
    assert hashlib.sha256(raw).hexdigest()==manifest['api_images'][view]['jpg_sha256']
    assert hashlib.sha256(im.tobytes()).hexdigest()==manifest['api_images'][view]['decoded_rgb_sha256']
    assert im.tobytes()==png.tobytes()
a=Workshop(manifest['seed'])
try: inp=Image.open(io.BytesIO(base64.b64decode(a.observe()['images_jpeg_base64']['wrist']))).convert('RGB')
finally:a.close()
im=ImageOps.contain(inp,(291,166),Image.Resampling.LANCZOS);x=942+(291-im.width)//2;y=132+(166-im.height)//2;truth=np.asarray(im,dtype=float)
out={'seed':manifest['seed'],'initial_sim_time_s':0,'checked_still_equal_RGB':True,'raw_resized_api_rgb_sha256':hashlib.sha256(im.tobytes()).hexdigest(),'inset_rect_xywh':[x,y,*im.size],'video_first_frame_decoded_vs_api':{}}
for mode in ['win','lose']:
    f=base/f'{mode}-{manifest["seed"]}.mp4';info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(f)]))
    video=next(x for x in info['streams'] if x['codec_type']=='video'); assert (video['width'],video['height'])==(1280,720)
    buf=subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-']); frame=np.frombuffer(buf,dtype=np.uint8).reshape(720,1280,3)
    delta=frame[y:y+im.height,x:x+im.width].astype(float)-truth;mse=float(np.mean(delta**2));mae=float(np.abs(delta).mean());psnr=10*math.log10(255**2/mse) if mse else float('inf')
    # H264 and 4:2:0 conversion do not preserve exact pixel equality. Broad
    # threshold detects an unrelated or geometrically distorted inset.
    assert mae<7 and psnr>28,(mode,mae,psnr)
    out['video_first_frame_decoded_vs_api'][mode]={'duration_s':float(info['format']['duration']),'fps':video['avg_frame_rate'],'RGB_mae_0_255':mae,'RGB_PSNR_dB':psnr,'file_sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
print(json.dumps(out,indent=2))
