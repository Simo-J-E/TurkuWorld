"""Author an original low-poly student prefab and attach it to the saved player.
No runtime mesh generation, external character package, or reference-image texture.
"""
import hashlib
import json
import math
import re
from pathlib import Path
import numpy as np
from unity_serialization import ROOT, Mesh, Scene, guid, meta, finish, write

BASE='Assets/Game/Characters/Student'
SCRIPT=BASE+'/StudentAvatar.cs'
RECORD=ROOT/BASE/'student-character.json'
SCENE=ROOT/'Assets/Turku/Scenes/TurkuWorld.unity'
MAT=guid('Assets/Turku/Materials/TurkuShared.mat')
def colour(h):return (*[int(h[i:i+2],16)/255 for i in (0,2,4)],0)
PURPLE=colour('5d3aa3');FOLD=colour('7353b5');SEAM=colour('3f2876')
SHIRT=colour('191b22');SKIN=colour('d2a07e');HAIR=colour('4b342a')
SOLE=colour('d4d7d1');DARK=colour('252a32')


def loft(m,rings,tint,sides=12):
    """Closed elliptical cross sections along Y: (y,rx,rz,cx,cz)."""
    points=[[(cx+rx*math.cos(k*math.tau/sides),y,cz+rz*math.sin(k*math.tau/sides)) for k in range(sides)] for y,rx,rz,cx,cz in rings]
    for low,high in zip(points,points[1:]):
        for k in range(sides):
            j=(k+1)%sides;m.quad(low[k],high[k],high[j],low[j],tint)
    for k in range(sides):
        j=(k+1)%sides
        y,rx,rz,cx,cz=rings[0];m.tri((cx,y,cz),points[0][k],points[0][j],tint)
        y,rx,rz,cx,cz=rings[-1];m.tri((cx,y,cz),points[-1][j],points[-1][k],tint)


def ellipsoid(m,c,r,tint,segments=12,rings=7):
    rows=[]
    for theta in np.linspace(-math.pi/2,math.pi/2,rings+1):
        rows.append((c[1]+r[1]*math.sin(theta),r[0]*math.cos(theta),r[2]*math.cos(theta),c[0],c[2]))
    loft(m,rows,tint,segments)


def block(m,c,size,tint):
    c=np.array(c);x,y,z=np.array(size)/2
    for normal,axis1,axis2 in [([1,0,0],[0,y,0],[0,0,z]),([-1,0,0],[0,y,0],[0,0,-z]),
                             ([0,1,0],[0,0,z],[x,0,0]),([0,-1,0],[0,0,-z],[x,0,0]),
                             ([0,0,1],[x,0,0],[0,y,0]),([0,0,-1],[-x,0,0],[0,y,0])]:
        normal=np.array(normal);a=np.array(axis1);b=np.array(axis2);mid=c+normal*np.array([x,y,z])
        m.quad(mid-a-b,mid+a-b,mid+a+b,mid-a+b,tint)


def polygon(m,c,u,v,points,tint):
    c=np.array(c);u=np.array(u);v=np.array(v)
    center=np.array(points).mean(0)
    for a,b in zip(points,points[1:]+points[:1]):m.tri(c+u*center[0]+v*center[1],c+u*a[0]+v*a[1],c+u*b[0]+v*b[1],tint)


def badge(m,c,w,h,index,normal=(0,0,1)):
    n=np.array(normal,float);up=np.array([0,1,0]);u=np.cross(up,n)
    c=np.array(c);palette=['eed053','e98c48','6bbaab','e4e6dc','d66580','78acd1','d7bcde']
    outer=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    if index%3==0:outer=[(math.cos(k*math.tau/14)*w/2,math.sin(k*math.tau/14)*h/2) for k in range(14)]
    polygon(m,c,u,up,outer,colour('ded6bc'))
    polygon(m,c+n*.0009,u,up,[(x*.85,y*.85) for x,y in outer],colour(palette[index%len(palette)]))
    ink=colour('343552');c=c+n*.0018
    kind=index%4
    if kind==0:
        star=[(math.cos(math.pi/2+k*math.pi/5)*w*(.27 if k%2==0 else .12),math.sin(math.pi/2+k*math.pi/5)*h*(.30 if k%2==0 else .13)) for k in range(10)]
        # Star is a simple fan around its centre, with no external lettering/font.
        polygon(m,c,u,up,star,ink)
    elif kind==1:
        for side in [-1,1]:
            p=c+u*w*.18*side+up*h*.13
            polygon(m,p,u,up,[(-w*.055,-h*.055),(w*.055,-h*.055),(w*.055,h*.055),(-w*.055,h*.055)],ink)
        polygon(m,c,u,up,[(-w*.22,-h*.10),(-w*.14,-h*.22),(w*.14,-h*.22),(w*.22,-h*.10),(w*.14,-h*.13),(-w*.14,-h*.13)],ink)
    elif kind==2:
        polygon(m,c,u,up,[(-w*.03,h*.33),(-w*.23,-h*.04),(-w*.02,-h*.04),(-w*.1,-h*.34),(w*.23,h*.08),(w*.03,h*.08)],ink)
    else:
        for side in [-1,1]:
            polygon(m,c,u,up,[(side*w*.28,0),(side*w*.06,h*.24),(side*w*.03,h*.15),(side*w*.18,0),(side*w*.03,-h*.15),(side*w*.06,-h*.24)],ink)


def parts():
    out={}
    torso=Mesh()
    loft(torso,[(.015,.175,.112,0,0),(.15,.184,.12,0,0),(.36,.22,.125,0,0),(.465,.237,.12,0,-.004),(.54,.135,.092,0,0)],SHIRT)
    # Crew neck and fabric hem stay black; overalls are tied below the T-shirt.
    loft(torso,[(.52,.070,.059,0,0),(.545,.067,.057,0,0)],colour('0e1016'))
    loft(torso,[(.535,.055,.049,0,0),(.607,.058,.050,0,0)],SKIN)
    out['Torso_black_Tshirt']=torso
    hip=Mesh()
    loft(hip,[(-.095,.178,.131,0,0),(-.025,.208,.145,0,0),(.085,.202,.136,0,0),(.12,.183,.125,0,0)],PURPLE)
    loft(hip,[(.089,.205,.139,0,0),(.123,.187,.129,0,0)],FOLD)
    block(hip,[0,.093,.134],[.115,.031,.018],DARK)
    block(hip,[.007,.094,.148],[.025,.027,.008],SOLE)
    block(hip,[0,-.025,.153],[.27,.16,.018],FOLD)
    badge(hip,[-.076,-.035,.166],.058,.062,6)
    for side in [-1,1]:
        # Rolled overall sleeves converge into a knot and hang down from the waist.
        loft(hip,[(-.19,.043,.030,side*.087,.17),(-.12,.047,.037,side*.07,.195),
                  (-.025,.044,.035,side*.04,.207),(.027,.045,.038,side*.025,.192)],FOLD,8)
        loft(hip,[(.015,.07,.035,side*.10,.14),(.067,.09,.04,side*.105,.124)],PURPLE,8)
        block(hip,[side*.174,-.066,-.076],[.045,.08,.05],SEAM)
    ellipsoid(hip,[0,.016,.193],[.068,.042,.042],PURPLE,10,5)
    out['Overalls_tied_waist']=hip
    head=Mesh()
    loft(head,[(.00,.059,.055,0,0),(.04,.084,.072,0,.004),(.10,.098,.08,0,0),
               (.19,.099,.083,0,0),(.245,.085,.074,0,-.003),(.265,.06,.06,0,-.007)],SKIN)
    for side in [-1,1]:
        ellipsoid(head,[side*.097,.13,-.005],[.022,.039,.024],SKIN,8,5)
        block(head,[side*.038,.155,.079],[.039,.022,.012],colour('e3e0d2'))
        block(head,[side*.038,.154,.087],[.016,.018,.007],colour('343a42'))
        block(head,[side*.038,.182,.080],[.041,.008,.010],HAIR)
    # Small nose and mouth, with a slightly faceted jaw and short brown hair.
    block(head,[0,.119,.085],[.027,.034,.034],colour('c58f70'))
    block(head,[0,.070,.078],[.052,.007,.006],colour('936953'))
    loft(head,[(.199,.103,.087,0,-.003),(.254,.096,.080,0,-.006),(.284,.063,.061,0,-.012),(.290,.018,.031,0,-.01)],HAIR)
    for x,y in [(-.052,.187),(-.010,.198),(.035,.21)]:
        block(head,[x,y,.079],[.030,.030,.014],HAIR)
    out['Head']=head
    for side,name in [(-1,'Left'),(1,'Right')]:
        arm=Mesh()
        loft(arm,[(-.25,.052,.051,side*.013,0),(-.13,.067,.06,side*.009,0),(-.018,.069,.067,0,0)],SKIN,10)
        loft(arm,[(-.135,.077,.070,side*.008,0),(-.02,.083,.078,0,0),(.020,.062,.061,0,0)],SHIRT,10)
        out[name+'_upper_arm']=arm
        fore=Mesh()
        loft(fore,[(-.237,.033,.033,0,0),(-.13,.046,.044,0,0),(.018,.053,.050,0,0)],SKIN,10)
        ellipsoid(fore,[0,-.264,.01],[.040,.066,.033],SKIN,10,6)
        ellipsoid(fore,[-side*.034,-.253,.027],[.017,.036,.019],SKIN,8,5)
        if side<0:loft(fore,[(-.202,.038,.038,0,0),(-.183,.04,.038,0,0)],PURPLE,10)
        out[name+'_forearm_hand']=fore
        thigh=Mesh()
        loft(thigh,[(-.418,.087,.093,0,0),(-.31,.108,.104,0,0),(-.08,.115,.108,0,0),(.02,.101,.108,0,0)],PURPLE)
        # Cargo pocket and stitched seams make the overalls deliberately baggy.
        block(thigh,[side*.106,-.205,.003],[.025,.13,.125],FOLD)
        block(thigh,[side*.12,-.145,.009],[.027,.025,.13],SEAM)
        for row in range(3):
            badge(thigh,[(-.018 if row%2 else .018),-.09-row*.112,.110],.07,.076,row+(0 if side<0 else 7))
            badge(thigh,[side*.122,-.22-row*.071,.01],.064,.058,row+13+(0 if side<0 else 5),[side,0,0])
        badge(thigh,[0,-.15,-.110],.086,.084,5+(0 if side<0 else 2),[0,0,-1])
        badge(thigh,[0,-.315,-.106],.082,.067,8+(0 if side<0 else 2),[0,0,-1])
        out[name+'_overalls_thigh']=thigh
        shin=Mesh()
        loft(shin,[(-.406,.087,.082,0,.013),(-.36,.094,.086,0,0),(-.17,.102,.097,0,0),(.015,.088,.092,0,0)],PURPLE)
        loft(shin,[(-.405,.090,.085,0,.012),(-.377,.092,.088,0,.010)],SEAM)
        for row in range(3):
            badge(shin,[.015 if row%2 else -.014,-.056-row*.105,.099],.070,.075,row+17+(0 if side<0 else 8))
            badge(shin,[side*.103,-.085-row*.104,0],.065,.066,row+20+(0 if side<0 else 3),[side,0,0])
        badge(shin,[0,-.16,-.101],.085,.072,6 if side<0 else 13,[0,0,-1])
        # Sneakers are part of each shin mesh and remain at the leg's ankle.
        loft(shin,[(-.500,.077,.154,0,.057),(-.478,.080,.160,0,.06),(-.442,.078,.153,0,.06),(-.382,.065,.090,0,.012)],DARK)
        loft(shin,[(-.501,.078,.157,0,.057),(-.475,.081,.160,0,.058)],SOLE)
        for z in [.07,.094,.118]:block(shin,[0,-.423,z],[.07,.008,.009],SOLE)
        out[name+'_overalls_shin_shoe']=shin
    return out


def folder(path):
    (ROOT/path).mkdir(parents=True,exist_ok=True)
    text=f'fileFormatVersion: 2\nguid: {guid(path)}\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n'
    write(path+'.meta',text)


def rig(scene,assets,parent=None):
    root=scene.go('Student - purple haalarit and black T-shirt',parent,static=False)
    hips=scene.go('Hips',root,pos=(0,.94,0),static=False)
    torso=scene.go('Torso',hips,static=False)
    head=scene.go('Head',torso,pos=(0,.555,0),static=False)
    nodes={'hips':hips,'torso':torso,'head':head};renderers={}
    def render(go,key):
        renderers[key]=scene.renderer(go,assets[key]['guid'],MAT,False,True)
    render(hips,'Overalls_tied_waist');render(torso,'Torso_black_Tshirt');render(head,'Head')
    for side,name,key in [(-1,'Left','left'),(1,'Right','right')]:
        ua=scene.go(name+' upper arm',torso,pos=(side*.235,.47,0),static=False)
        fa=scene.go(name+' forearm',ua,pos=(side*.013,-.245,0),static=False)
        thigh=scene.go(name+' thigh',hips,pos=(side*.11,-.02,0),static=False)
        shin=scene.go(name+' shin and shoe',thigh,pos=(0,-.415,0),static=False)
        for go,part in [(ua,'upper_arm'),(fa,'forearm_hand'),(thigh,'overalls_thigh'),(shin,'overalls_shin_shoe')]:render(go,name+'_'+part)
        nodes.update({key+'UpperArm':ua,key+'Forearm':fa,key+'Thigh':thigh,key+'Shin':shin})
    fields=''.join(f'  {name}: {{fileID: {go["transform"]}}}\n' for name,go in nodes.items())
    fields+=f'  headRenderer: {{fileID: {renderers["Head"]}}}\n'
    scene.mono(root,SCRIPT,fields)
    return root,nodes


def fragment(scene,name):
    tmp=f'.artifacts/{name}.unity';scene.save(tmp);p=ROOT/tmp;text=p.read_text()
    result=text[text.index('--- !u!1 &'):text.index('--- !u!1660057539')]
    p.unlink();Path(str(p)+'.meta').unlink()
    return result


def main():
    old=json.loads(RECORD.read_text()) if RECORD.exists() else {}
    scene_text=SCENE.read_text()
    docs={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',scene_text,re.M|re.S)}
    before=dict(docs)
    if old:
        own=''.join(f'--- !u!{docs[i][0]} &{i}\n{docs[i][1]}' for i in old['scene_ids'])
        if hashlib.sha256(own.encode()).hexdigest()!=old['fragment_sha256']:raise RuntimeError('Student rig has manual edits; preserve them before regenerating.')
        for i,h in old['owned_player_document_hashes'].items():
            typ,b=docs[int(i)]
            if hashlib.sha256(b.encode()).hexdigest()!=h:raise RuntimeError('Player/camera was edited; preserve changes before regenerating.')
        for i in old['scene_ids']:docs.pop(i)
    for path in ['Assets/Game/Characters',BASE,BASE+'/Meshes']:folder(path)
    meta(SCRIPT,'MonoImporter')
    assets={}
    for key,m in parts().items():
        path=BASE+'/Meshes/Student_'+key+'.asset';rec=m.save(path,key)
        if (ROOT/(path+'.regenerated')).exists():raise RuntimeError('Modified student mesh needs review: '+path)
        assets[key]=dict(path=path,sha256=hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),**rec)
    # A complete reusable character prefab with all mesh and joint references.
    prefab_scene=Scene();prefab_root,prefab_nodes=rig(prefab_scene,assets)
    pf=fragment(prefab_scene,'student-prefab')
    prefab_path=BASE+'/Student.prefab';write(prefab_path,'%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n'+pf);meta(prefab_path,'PrefabImporter')
    if (ROOT/(prefab_path+'.regenerated')).exists():raise RuntimeError('Modified character prefab needs review')
    player=next(i for i,(t,b) in docs.items() if t=='1' and re.search(r'm_Name: "Player -',b))
    player_tr=next(i for i,(t,b) in docs.items() if t=='4' and f'm_GameObject: {{fileID: {player}}}' in b)
    controller_guid=guid('Assets/Turku/Scripts/ExplorerController.cs')
    controller_id=next(i for i,(t,b) in docs.items() if t=='114' and controller_guid in b and f'm_GameObject: {{fileID: {player}}}' in b)
    camera_go=next(i for i,(t,b) in docs.items() if t=='1' and 'm_Name: "Player Camera"' in b)
    camera_tr=next(i for i,(t,b) in docs.items() if t=='4' and f'm_GameObject: {{fileID: {camera_go}}}' in b)
    new_scene=Scene();new_scene.nextid=max(i for i in docs if i<2_000_000_000)+1000
    parent={'transform':player_tr,'children':[]}
    avatar,nodes=rig(new_scene,assets,parent)
    body=docs[player_tr][1]
    if old:body=body.replace(f'  - {{fileID: {old["root_transform"]}}}\n','')
    body=body.replace('  m_Children:\n',f'  m_Children:\n  - {{fileID: {avatar["transform"]}}}\n')
    docs[player_tr]=('4',body)
    body=docs[camera_tr][1]
    body=re.sub(r'm_LocalPosition: \{[^}]+\}', 'm_LocalPosition: {x: 0.3, y: 2.146, z: -3.317}',body)
    body=re.sub(r'm_LocalRotation: \{[^}]+\}', 'm_LocalRotation: {x: 0.10452846, y: 0, z: 0, w: 0.99452190}',body)
    docs[camera_tr]=('4',body)
    body=docs[controller_id][1]
    body=re.sub(r'  thirdPerson:.*?  cameraCollisionMask:\n    serializedVersion: 2\n    m_Bits: \d+\n','',body,flags=re.S)
    body+='  thirdPerson: 1\n  thirdPersonDistance: 3.4\n  cameraPivotHeight: 1.4\n  firstPersonEyeHeight: 1.67\n  cameraCollisionMask:\n    serializedVersion: 2\n    m_Bits: 4294967291\n'
    docs[controller_id]=('114',body)
    new=fragment(new_scene,'student-scene');scene_ids=[int(i) for i in re.findall(r'^--- !u!\d+ &(\d+)',new,re.M)]
    text='%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n'
    text+=''.join(f'--- !u!{typ} &{i}\n{b}' for i,(typ,b) in docs.items() if typ!='1660057539')+new
    text+=''.join(f'--- !u!{typ} &{i}\n{b}' for i,(typ,b) in docs.items() if typ=='1660057539')
    allowed={player_tr,camera_tr,controller_id,*old.get('scene_ids',[])}
    changed=[i for i in before if i not in allowed and docs.get(i)!=before[i]]
    if changed:raise RuntimeError('Unrelated scene changes: '+str(changed))
    SCENE.write_text(text)
    report=dict(version='0.4.4',design='Original low-poly student; purple patch-covered overalls tied at the waist, black crew-neck T-shirt, sneakers, short brown hair. Reference photograph guides clothing only; no person reproduced.',
                assets=assets,prefab=prefab_path,scene_ids=scene_ids,root_transform=avatar['transform'],player_transform=player_tr,
                fragment_sha256=hashlib.sha256(new.encode()).hexdigest(),
                owned_player_document_hashes={str(i):hashlib.sha256(docs[i][1].encode()).hexdigest() for i in [player_tr,camera_tr,controller_id]},
                joints={name:go['transform'] for name,go in nodes.items()},
                unrelated_scene_documents_changed=changed,preserved_existing_documents=len(before)-len(allowed),
                camera=dict(default='third person',distance_m=3.4,toggle='V',orbit='Alt + mouse',zoom='mouse wheel',obstacles='Sphere casts ignore the player; retract immediately; smooth return'),
                runtime_tested=False)
    RECORD.write_text(json.dumps(report,indent=2)+'\n');meta(str(RECORD.relative_to(ROOT)),'TextScriptImporter');finish()
    print('Saved student prefab and visible player:',len(assets),'meshes,',sum(a['triangles'] for a in assets.values()),'triangles; unrelated scene documents unchanged.')


if __name__=='__main__':main()
