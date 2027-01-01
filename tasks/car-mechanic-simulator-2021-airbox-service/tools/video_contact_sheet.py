'''Sample 24 evenly spaced frames in actual MP4 and retain 6×4 contact sheet.'''
import json,subprocess,sys,io
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
f=Path(sys.argv[1]);out=Path(sys.argv[2]);info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(f)]));duration=float(info['format']['duration']);v=next(s for s in info['streams'] if s['codec_type']=='video');assert (v['width'],v['height'])==(1280,720) and duration<=300
w,h=320,180;sheet=Image.new('RGB',(w*6,(h+18)*4),(15,20,24));d=ImageDraw.Draw(sheet);font=ImageFont.load_default(12)
n=int(v.get('nb_frames') or round(duration*float(v['avg_frame_rate'].split('/')[0])/float(v['avg_frame_rate'].split('/')[1])));indices=[round((n-1)*i/23) for i in range(24)];assert len(set(indices))==24
expr='+'.join(f'eq(n\\,{k})' for k in indices);raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-vf',f'select={expr},scale={w}:{h}','-vsync','vfr','-f','rawvideo','-pix_fmt','rgb24','-']);assert len(raw)==24*w*h*3,(len(raw),n)
for i,k in enumerate(indices):
 im=Image.frombytes('RGB',(w,h),raw[i*w*h*3:(i+1)*w*h*3]);x=i%6*w;y=i//6*(h+18);sheet.paste(im,(x,y));d.text((x+3,y+h+2),f'#{i+1:02}/24 source frame {k}',fill=(220,230,240),font=font)
sheet.save(out);print(json.dumps({'video':f.name,'duration_s':duration,'dimensions':[1280,720],'fps':v['avg_frame_rate'],'sampled_frames':24,'output':out.name},indent=2))
