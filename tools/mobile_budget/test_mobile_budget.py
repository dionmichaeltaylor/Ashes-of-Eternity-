import unittest,tempfile,json,struct,hashlib
from pathlib import Path
from PIL import Image
from audit_assets import bytes_format,full_mips,ctex_info,read_import,glb_info,semantic,SELECTED
from texture_profile import COMMON,transform,apply,restore
from audit_terrain import chunks,intersects
class Tests(unittest.TestCase):
 def test_ASTC(self):self.assertEqual(full_mips(1024,1024),10);self.assertEqual(bytes_format(1024,1024,35,10),1398128)
 def test_NPOT(self):self.assertEqual(bytes_format(7,5,35,2),96);self.assertEqual(bytes_format(7,5,4,2),126);self.assertIsNone(bytes_format(100,100,999))
 def test_header(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'x.ctex';b=struct.pack('<4s8I',b'GST2',1,4,4,0,0,0,0,0)+struct.pack('<IHHII',0,4,4,0,35);p.write_bytes(b+bytes(16));self.assertTrue(ctex_info(p)['raw_payload_verified']);p.write_bytes(b+bytes(15));self.assertRaises(ValueError,ctex_info,p)
 def test_import(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'x.import';p.write_text('[remap]\npath.astc="res://a.ctex"\n[params]\nmipmaps/generate=true\ncompress/mode=2\n');self.assertTrue(read_import(p)['params']['mipmaps/generate']);self.assertEqual(read_import(p)['paths']['path.astc'],'res://a.ctex')
  self.assertEqual(semantic(Path('DampEarth_AR.webp')),'sRGB_albedo_linear_roughness_alpha');self.assertEqual(semantic(Path('DampEarth_N.webp')),'normal_linear')
 def test_glb(self):
  j={'asset':{'version':'2.0'},'accessors':[{'count':4},{'count':6}],'meshes':[{'primitives':[{'attributes':{'POSITION':0},'indices':1,'mode':4}]}]};b=json.dumps(j).encode();b+=b' '*((-len(b))%4)
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'a.glb';p.write_bytes(struct.pack('<III',0x46546c67,2,20+len(b))+struct.pack('<II',len(b),0x4e4f534a)+b);self.assertEqual(glb_info(p)['source_triangles'],2)
 def test_profile(self):
  old='[params]\n'+''.join(k+'=0\n'for k in COMMON)+'compress/normal_map=0\n';self.assertIn('compress/normal_map=1',transform(old,True));self.assertIn('compress/normal_map=2',transform(old,False));self.assertRaises(ValueError,transform,old.replace('compress/mode=0\n',''),True)
 def test_restore(self):
  with tempfile.TemporaryDirectory()as d:
   r=Path(d)/'crypt';f=r/'art/greyhaven/ground_art';f.mkdir(parents=True);old='[params]\n'+''.join(k+'=0\n'for k in COMMON)+'compress/normal_map=0\n';h={}
   for name in SELECTED:
    p=f/name;Image.new('RGB',(4,4),(1,2,3)).save(p);h[name]=hashlib.sha256(p.read_bytes()).hexdigest();Path(str(p)+'.import').write_text(old)
   backup=Path(d)/'backup';apply(r,backup);restore(r,backup)
   self.assertTrue(all(hashlib.sha256(p.read_bytes()).hexdigest()==h[p.name] for p in f.glob('*.webp')));self.assertTrue(all(p.read_text()==old for p in f.glob('*.import')))
 def test_chunks_bounds(self):
  b=(-43,-51,43,45);cs=chunks(b);self.assertEqual(len(cs),36);self.assertEqual(sum((c-a)*(d-b)for a,b,c,d in cs),86*96);self.assertTrue(intersects({'p':[0,1,0],'range':2},(-1,-1,1,1)));self.assertFalse(intersects({'p':[20,1,20],'range':2},(-1,-1,1,1)))
if __name__=='__main__':unittest.main(verbosity=2)
