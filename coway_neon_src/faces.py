import cv2, numpy as np, json, subprocess
SRC="/root/.claude/uploads/97f62e25-42ba-5cd2-b840-224a4e792a11/7b298bb8-4793.mp4"
raw=subprocess.run(["ffmpeg","-v","error","-i",SRC,"-vf","fps=30,scale=720:1280","-f","rawvideo","-pix_fmt","gray","-"],capture_output=True).stdout
F=np.frombuffer(raw,np.uint8).reshape(-1,1280,720)
cc=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
out=[]
for i,g in enumerate(F):
    fs=cc.detectMultiScale(g,1.1,6,minSize=(70,70))
    if len(fs): x,y,w,h=max(fs,key=lambda f:f[2]); out.append([i,int(x+w/2),int(y+h/2),int(w)])
    else: out.append([i,None,None,None])
json.dump(out,open("faces.json","w"))
for i,x,y,w in out[::8]: print(f"{i/30:5.2f}",x,y,w)
