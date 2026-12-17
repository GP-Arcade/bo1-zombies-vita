import sys,os,time
R=os.environ['BO1_REPO']+'/converter'
sys.path.insert(0,R+'/tools'); sys.path.insert(0,R+'/zonereader')
import zr_runtime, zr_load_gen
src,dst=sys.argv[1:3]
t=time.time()
z=zr_runtime.Zone(open(src,'rb').read(),'mod'); L=zr_runtime.Loader(z); L.load_zone(); z.write_zmap(dst); print(dst,time.time()-t)
