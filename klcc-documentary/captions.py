"""words.json (whisper timings on the original narration) -> captions.ass : word-highlight subtitles + scene titles."""
import json,sys
SEG=[(0.0,6.83,.45),(7.30,16.64,7.15),(17.23,25.36,16.1),(25.87,32.60,24.35),(33.0,42.34,30.95)];TEMPO=1.075   # same as score.py
LINES="""Di tengah-tengah|Ibu Kota Kuala Lumpur|berdiri megah|sebuah mercu_tanda|yang menjadi kebanggaan|rakyat Malaysia.
Tetapi tahukah anda,|menara berkembar ini|mula dibina|pada tahun 1993|dan siap sepenuhnya|pada tahun 1998.
Keistimewaannya|terletak pada|jambatan udara|yang menghubungkan|kedua-dua menara|menjadikannya antara|bangunan paling ikonik|di dunia.
Apabila malam menjelma,|cahaya yang menerangi|menara ini menjadikan|Kuala Lumpur kelihatan|begitu memukau.
KLCC bukan sekadar|bangunan tinggi.|Ia adalah|simbol kemajuan,|kebanggaan,|dan identiti Malaysia.|Inilah kebanggaan kita.""".split('\n')
def tc(t): t=max(t,0);return f'{int(t//3600)}:{int(t//60%60):02d}:{t%60:05.2f}'
def main(wj,out):
    W=[]
    for a,b,w in json.load(open(wj)):
        if w.startswith('-'): W[-1]=(W[-1][0],b,W[-1][2]+w)
        else: W.append((a,b,w))
    ev=[];i=0;n=0
    for (sa,sb,at),line in zip(SEG,LINES):
        ch=[c.split() for c in line.split('|')];tm=[]
        for k,c in enumerate(ch):
            r=[]
            for w in c:
                a,b,h=W[i];i+=1;w=w.replace('_',' ');assert h.replace(' ','').lower()==w.replace(' ','').lower(),(h,w)
                if not tm and not r: a=min(a,sa+.03)
                r.append((at+(a-sa)/TEMPO,at+(b-sa)/TEMPO,w))
            tm.append(r)
        for k,r in enumerate(tm):
            end=tm[k+1][0][0] if k+1<len(tm) and tm[k+1][0][0]-r[-1][1]<.5 else r[-1][1]+.25
            for j,(a,b,_) in enumerate(r):
                e=r[j+1][0] if j+1<len(r) else end
                if e-a<.02: continue
                txt=' '.join(('{\\c&H3FC8FF&}%s{\\c&HFFFFFF&}' if m==j else '%s')%x[2] for m,x in enumerate(r))
                pop='{\\fscx94\\fscy94\\t(0,90,\\fscx100\\fscy100)}' if j==0 else ''
                ev.append(f'Dialogue: 1,{tc(a)},{tc(e)},Cap,,0,0,0,,{{\\pos(540,1440)}}{pop}{txt}');n+=1
    assert i==len(W),(i,len(W))
    def title(a,b,eye,big,sub,size=92,y=250):
        f='\\fad(450,450)';m=lambda y0:f'\\move(540,{y0+16},540,{y0},0,700)'
        ev.append(f'Dialogue: 0,{tc(a)},{tc(b)},Eye,,0,0,0,,{{{f}{m(y)}}}{eye}')
        k=big.count('\\N')+1;ev.append(f'Dialogue: 0,{tc(a+.12)},{tc(b)},Big,,0,0,0,,{{{f}{m(y+34+int(size*.6*k))}\\fs{size}}}{big}')
        if sub: ev.append(f'Dialogue: 0,{tc(a+.24)},{tc(b)},Sub,,0,0,0,,{{{f}{m(y+78+int(size*1.18*k))}}}{sub}')
    title(.5,5.2,'KUALA LUMPUR, MALAYSIA','MENARA BERKEMBAR\\NPETRONAS','Mercu tanda negara',82)
    title(8.4,12.6,'SEJARAH PEMBINAAN','1993 – 1998','88 tingkat  •  452 meter',118)
    title(16.5,21.0,'JAMBATAN UDARA','SKYBRIDGE','Tingkat 41 & 42  •  170 meter dari tanah',112)
    title(24.8,29.2,'TAMAN KLCC','KLCC WAKTU MALAM','',58,62)
    title(35.0,39.5,'SIMBOL KEMAJUAN','KEBANGGAAN\\NMALAYSIA','Menara Berkembar Petronas, KLCC',98,150)
    st='Style: {n},{f},{s},{c},&H00FFFFFF,{o},&H96000000,0,0,0,0,100,100,{sp},0,1,{bo},{sh},5,40,40,0,1'
    S=[st.format(n='Cap',f='KLFont800',s=72,c='&H00FFFFFF',o='&H00181008',sp=0,bo=5,sh=2),st.format(n='Eye',f='KLFont800',s=40,c='&H003FC8FF',o='&H28181008',sp=6,bo=3,sh=1.5),
       st.format(n='Big',f='KLFont800',s=92,c='&H00FFFFFF',o='&H64181008',sp=1,bo=3,sh=2.5),st.format(n='Sub',f='KLFont700',s=42,c='&H00FFFFFF',o='&H50181008',sp=1,bo=2.4,sh=1.5)]
    open(out,'w').write('[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\nYCbCr Matrix: TV.709\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n'+'\n'.join(S)+'\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n'+'\n'.join(ev)+'\n');print(n,'caption events')
main(*sys.argv[1:3])
