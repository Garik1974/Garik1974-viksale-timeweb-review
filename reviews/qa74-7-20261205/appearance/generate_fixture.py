"""Generate an exact geometric raster test fixture, not a product photograph or visual reference."""
from pathlib import Path
from PIL import Image, ImageDraw, features
import PIL,hashlib,json
root=Path(__file__).resolve().parent
out=root/'fixture/uploads/biz/p/qa32-sample.webp'
out.parent.mkdir(parents=True,exist_ok=True)
im=Image.new('RGB',(320,240),(244,246,247));draw=ImageDraw.Draw(im)
# An intentionally non-photographic geometric item; all coordinates and colors are fixed.
for row in range(6):
 for col in range(8):
  if (row+col)%2:draw.rectangle((col*40,row*40,col*40+39,row*40+39),fill=(234,238,240))
draw.rectangle((87,51,233,193),fill=(66,90,106),outline=(24,43,56),width=4)
draw.polygon(((89,53),(160,20),(231,53),(160,86)),fill=(123,147,160),outline=(24,43,56))
draw.line((160,86,160,192),fill=(24,43,56),width=3)
draw.rectangle((115,111,205,153),fill=(244,246,247))
# Binary 010101 test marker; no name, real contact, logo, or external image input.
for j,bit in enumerate((0,1,0,1,0,1)):
 x=123+j*13
 draw.rectangle((x,122,x+6,142),fill=(24,43,56) if bit else (180,192,199))
im.save(out,format='WEBP',lossless=True,quality=100,method=6,exact=True)
b=out.read_bytes();meta={'schema':'viksale.qa747.synthetic-media-fixture/v1','classification':'TEST_ONLY_SYNTHETIC_GEOMETRIC_RASTER_NOT_NATIVE_PRODUCT_ASSET','uri':'/uploads/biz/p/qa32-sample.webp','relative_path':'fixture/uploads/biz/p/qa32-sample.webp','width':320,'height':240,'mime':'image/webp','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'generator':'generate_fixture.py','generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'pillow_version':PIL.__version__,'webp_version':features.version_module('webp'),'deterministic_coordinates_colors':True,'external_media_or_network':False,'fixture_source':'Pinned commerce archive inputs/ddl/qa33/local-synthetic-seed.sql references qa32-sample.webp for synthetic SKU32055. QA747 provides test-only image at that exact URL.','native_reference_replacement':False}
(root/'FIXTURE-PINS.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(meta,ensure_ascii=False,indent=2))
