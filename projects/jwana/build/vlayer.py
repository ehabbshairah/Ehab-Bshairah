import json, subprocess, os
P=json.load(open('pieces.json')); FPS=30; SRC='../src/menu.mp4'
os.makedirs('pcs',exist_ok=True); lst=[]; done=0
for i,p in enumerate(P):
    n=round((p['o']+p['d'])*FPS)-done; done+=n
    out=f'pcs/{i:02d}.mp4'
    vf='crop=592:1196:0:84,scale=620:1252:flags=lanczos'
    if p['b']-p['a']<1e-6:
        cmd=['ffmpeg','-y','-loglevel','error','-ss',str(p['a']),'-i',SRC,'-frames:v','1','-f','image2','pcs/f.png']
        subprocess.run(cmd,check=True)
        cmd=['ffmpeg','-y','-loglevel','error','-loop','1','-framerate',str(FPS),'-i','pcs/f.png','-vf',vf+',format=yuv420p','-frames:v',str(n),'-c:v','libx264','-crf','14','-preset','fast',out]
    else:
        k=p['d']/(p['b']-p['a'])
        cmd=['ffmpeg','-y','-loglevel','error','-i',SRC,'-vf',f"trim={p['a']}:{p['b']+0.05},setpts=(PTS-STARTPTS)*{k:.5f},fps={FPS},{vf},tpad=stop_mode=clone:stop_duration=1,format=yuv420p",
             '-frames:v',str(n),'-an','-c:v','libx264','-crf','14','-preset','fast',out]
    subprocess.run(cmd,check=True); lst.append(f"file '{os.path.abspath(out)}'")
    print(i, n, 'frames', 'speed %.2f'%((p['b']-p['a'])/p['d']) )
open('pcs/list.txt','w').write('\n'.join(lst))
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i','pcs/list.txt','-c','copy','phone.mp4'],check=True)
print('total frames', done)
