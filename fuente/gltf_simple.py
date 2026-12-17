import json,numpy as np,os
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(G,binb,k):
    a=G['accessors'][k];bv=G['bufferViews'][a['bufferView']];dt=CT[a['componentType']];n=NC[a['type']]
    off=bv.get('byteOffset',0)+a.get('byteOffset',0);st=bv.get('byteStride',0);isz=np.dtype(dt).itemsize*n
    if st and st!=isz:
        raw=np.frombuffer(binb,np.uint8,count=st*(a['count']-1)+isz,offset=off)
        arr=np.stack([np.frombuffer(raw[j*st:j*st+isz].tobytes(),dt) for j in range(a['count'])])
    else: arr=np.frombuffer(binb,dt,count=a['count']*n,offset=off).reshape(a['count'],n)
    arr=arr.astype(np.float64)
    if a.get('normalized'):
        arr=arr/np.iinfo(dt).max
    return arr
def mat(n):
    if 'matrix' in n: return np.array(n['matrix']).reshape(4,4).T
    T=np.eye(4);T[:3,3]=n.get('translation',[0,0,0])
    x,y,z,w=n.get('rotation',[0,0,0,1])
    R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    S=np.diag(n.get('scale',[1,1,1]));M=np.eye(4);M[:3,:3]=R@S;return T@M
def cargar(d,nom):
    f=[x for x in os.listdir(d) if x.endswith('.gltf')][0];G=json.load(open(os.path.join(d,f)))
    binb=open(os.path.join(d,G['buffers'][0]['uri']),'rb').read()
    prims=[]
    def rec(ni,M):
        n=G['nodes'][ni];M=M@mat(n)
        if 'mesh' in n:
            for p in G['meshes'][n['mesh']]['primitives']:
                P=acc(G,binb,p['attributes']['POSITION']);N=acc(G,binb,p['attributes']['NORMAL']);U=acc(G,binb,p['attributes']['TEXCOORD_0'])
                I=acc(G,binb,p['indices']).astype(np.int64).reshape(-1,3)
                P=(np.c_[P,np.ones(len(P))]@M.T)[:,:3];Nm=np.linalg.inv(M[:3,:3]).T;N=N@Nm.T;N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
                m=G['materials'][p.get('material',0)];pb=m.get('pbrMetallicRoughness',{})
                tex=None
                if 'baseColorTexture' in pb:
                    tex=os.path.join(d,G['images'][G['textures'][pb['baseColorTexture']['index']]['source']]['uri'])
                prims.append(dict(P=P,N=N,U=U,I=I,tex=tex,col=pb.get('baseColorFactor',[1,1,1,1]),mr=pb.get('metallicFactor',1),ro=pb.get('roughnessFactor',1),alpha=m.get('alphaMode'),mat=m.get('name')))
        for c in n.get('children',[]): rec(c,M)
    for r in G['scenes'][G.get('scene',0)]['nodes']: rec(r,np.eye(4))
    return prims
