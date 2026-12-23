# jobs.py EXE STKDIR OUTDIR: each sample goes to one plain job (nearest the leaf wins); also writes OUTDIR/K.{start,play,slow}.folded
import sys,struct,bisect,collections,io,contextlib
A=sys.argv; EXE=A[1]; DIR=A[2]; OUT=A[3]; sys.argv=['flame.py','none']
src=open(__file__.replace('jobs.py','flame.py')).read().split("\nif sys.argv[1] == 'fold'")[0]
g={}; exec(compile(src,'flame','exec'),g)
exe=EXE; syms,lo,hi=g['symbols'](exe); addrs=[a for a,_ in syms]; cache={}
def name(a):
    if a not in cache:
        i=bisect.bisect_right(addrs,a)-1; cache[a]=g['short'](syms[i][1]) if i>=0 else '?'
    return cache[a]
def load(k):
    raw=open(DIR+'/P1%s.STK'%k,'rb').read()
    m,v,hz,t,n,d,words,nm=struct.unpack_from('<8I',raw,0)
    marks=struct.unpack_from('<%dI'%nm,raw,36); w=struct.unpack_from('<%dI'%words,raw,36+4*nm)
    starts=[];i=0
    while i<words: starts.append(i); i+=w[i]+1
    st=[]
    for s in starts:
        fr=w[s+1:s+1+w[s]]
        if fr[0]==1: st.append(['(DOS/DPMI)']); continue
        o=[]
        for j,a in enumerate(fr):
            if not lo<=a<hi: break
            o.append(name(a if j==0 else a-1))
        st.append((o or ['(outside)'])[::-1])
    idx=[bisect.bisect_left(starts,x) for x in marks]
    return hz,st,idx,d
def show(t,L,hz,no=12,ni=30):
    n=len(L) or 1; own=collections.Counter(s[-1] for s in L); inc=collections.Counter(f for s in L for f in set(s))
    print('  [%s] %.1f s'%(t,len(L)/hz)); print('   own:',', '.join('%s %.1f'%(f[-40:],100*c/n) for f,c in own.most_common(no)))
    print('   inc:',', '.join('%s %.1f'%(f[-38:],100*c/n) for f,c in inc.most_common(ni+14) if c<0.9*n))

JOBS=[('push to the video card','DOSVESA_UpdateWindowFramebuffer'),('present: enlarge/copy to back buffer','SDLRendererGraphicsDriver::Present'),('fade step','ScreenFadeSoftware::'),('crossfade step','ScreenCrossfade::'),
('draw sprites','SDLRendererGraphicsDriver::RenderToBackBuffer'),('prepare object and character pictures','prepare_room_sprites'),('copy the room background','draw_room_background'),('rest of scene set-up','construct_game_scene'),('rest of scene set-up','render_graphics'),
('find a walking path','find_route'),('walkable areas','prepare_walkable_areas'),('move and animate characters','update_character_move_and_anim'),('move and animate characters','update_game_objects'),('screenshot to disk','SaveScreenShot'),('load or leave a room','load_new_room'),('load or leave a room','unload_old_room'),('restore the save game','try_restore_save'),('load the game data','start_game'),
('sound and music','load_sound'),('sound and music','sync_audio'),('sound and music','Midi'),('sound and music','dos_audio'),('read keyboard and mouse','sys_evt_process_pending'),('run scripts','CallScriptFunction')]
def job(s):
    if s==['(DOS/DPMI)']: return 'DOS and memory host (disk, swapping, interrupts)'
    if len(s)>1 and s[-2]=='UpdateGameOnce' and ('uclock' in s[-1] or s[-1]=='divdi3'): return 'my own measuring'
    for f in reversed(s):
        if f in('UpdateGameOnce','GameLoopUntilEvent'): return 'rest of the game tick'
        for n,p in JOBS:
            if p in f: return n
    return 'other'
def table(t,L,hz,frames):
    c=collections.Counter(map(job,L)); n=len(L) or 1
    print('  [%s] %.1f s%s'%(t,n/hz,', %d frames, %.1f ms each'%(frames,1000*n/hz/frames) if frames else ''))
    for j,v in c.most_common(9): print('     %5.1f%% %s  %s'%(100*v/n,('%7.2f ms'%(1000*v/hz/frames) if frames else '%7.2f s'%(v/hz)),j))
def dump(k,w,L):
    c=collections.Counter(';'.join(s) for s in L)
    open('%s/%s.%s.folded'%(OUT,k,w),'w').writelines('%s %d\n'%x for x in sorted(c.items()))
for k in A[4:]:
    hz,st,ix,d=load(k); T=[st[a:b] for a,b in zip(ix,ix[1:])]; start=st[:ix[0]]
    if k.startswith('SH'):
        lim=1.0 if k=='SH32' else 0.6
        P=[x for x in T if 0.1<len(x)/hz<lim]; W=[x for x in T if len(x)/hz>=lim]; fr=len(P)
    else:
        P=[[s for s in x if 'WaitForNextFrame' not in s] for x in T if len(x)<hz/4]; W=[x for x in T if len(x)>=hz/4]; fr=len(P)
    print('==',k,'dropped',d); P=[s for x in P for s in x]; n=len(W); W=[s for x in W for s in x]
    table('start',start,hz,0); table('play',P,hz,fr); table('%d long ticks'%n,W,hz,0)
    dump(k,'start',start); dump(k,'play',P); dump(k,'slow',W)
