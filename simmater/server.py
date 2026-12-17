import json, os, urllib.request, urllib.error, re, io, html
from functools import lru_cache
from datetime import datetime,timedelta,timezone
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor as col
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
from math import pi,cos,sin
base=os.environ['AVICO_ORIGIN']
home='https://'+os.environ.get('RENDER_EXTERNAL_HOSTNAME','avico-simmater.onrender.com')
def origin(path,body=None):
 req=urllib.request.Request(base+path,data=body,headers={'Content-Type':'application/json','Accept':'application/json'})
 try:
  with urllib.request.urlopen(req,timeout=15) as r:return r.status,r.read()
 except urllib.error.HTTPError as e:return e.code,e.read()
@lru_cache(maxsize=1)
def picture():
 code,photo=origin('/guardia.jpg')
 if code!=200 or not photo.startswith(b'\xff\xd8'):raise ValueError()
 return photo
def app(e,start):
 path=e['PATH_INFO']
 def out(status,data,typ='text/html; charset=utf-8',extra=[]):
  data=data.encode() if isinstance(data,str) else data
  start(str(status)+' '+{200:'OK',302:'Found',404:'Not Found',503:'Service Unavailable'}.get(status,'Error'),[('Content-Type',typ),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),('Content-Length',str(len(data)))]+extra)
  return [data]
 try:
  if path=='/health':return out(200,'OK','text/plain')
  if path=='/docente':return out(302,'',extra=[('Location',base+'/docente')])
  if path=='/guardia.jpg':return out(200,picture(),'image/jpeg')
  if path=='/api' and e['REQUEST_METHOD']=='POST':
   size=int(e.get('CONTENT_LENGTH') or 0)
   if not 0<size<=2048 or not e.get('CONTENT_TYPE','').startswith('application/json'):return out(400,'{}','application/json')
   status,b=origin('/api',e['wsgi.input'].read(size))
   json.loads(b)
   return out(status,b,'application/json')
  if path in ('/','/evaluacion'):
   code,b=origin('/portal')
   if code!=200:raise ValueError()
   page=json.loads(b)['page']
   if not page.startswith('<!doctype html>'):raise ValueError()
   return out(200,page)
  if path=='/avico':
   return out(200,'<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AVICO® Salud</title><style>body{max-width:740px;margin:9vh auto;padding:24px;background:#f3f8ff;color:#102957;font:18px/1.5 Arial}a{display:block;background:white;color:#1655a4;border-radius:14px;padding:20px;margin:16px 0;text-decoration:none;font-weight:bold}h1{font-size:46px;margin:0}</style><h1>AVICO® Salud</h1>Educación médica y simulación obstétrica<a href="https://curso-hemorragia-obstetrica-avico.onrender.com/">Aula · Curso de hemorragia obstétrica</a><a href="/">SIM-MATER · Evaluación por casos clínicos</a><a href="https://avico-libreria-medica.onrender.com/">Librería médica</a>Dr. Alejandro Lenin Villalobos Rodríguez</html>')
  if re.fullmatch('/(verificar|pdf)/[a-f0-9-]{36}',path):
   uid=path.split('/')[-1]
   code,b=origin('/credencial/'+uid)
   if code!=200:return out(404,'Constancia no encontrada o revocada.')
   info=json.loads(b)
   if path.startswith('/pdf/'):return out(200,certificate(info),'application/pdf',[('Content-Disposition','attachment; filename="Constancia-AVICO.pdf"')])
   return out(200,'<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AVICO® Salud</title><main style="font:18px/1.6 Arial;color:#102957;max-width:680px;margin:10vh auto;padding:24px"><b>AVICO® SALUD</b><h1>Constancia vigente</h1><h2>'+html.escape(info['name'])+'</h2>Hemorragia obstétrica · Del Código Mater al control quirúrgico avanzado<p>Folio '+info['folio']+'</p>Fecha de expedición · '+stamp(info)+'</main>')
  return out(404,'No encontrado')
 except Exception:return out(503,'Servicio temporalmente no disponible. Intente de nuevo en unos minutos.')
def stamp(info):return datetime.fromtimestamp(info['issued']/1000,timezone(timedelta(hours=-5))).strftime('%d/%m/%Y')
def certificate(info):
 buf=io.BytesIO()
 name=info['name']
 fonts={'M':'Helvetica','B':'Helvetica-Bold','R':'Times-Roman','G':'Times-Bold'}
 W,H=792,612
 file=buf
 c=canvas.Canvas(file,pagesize=(W,H))
 c.setTitle('AVICO Salud | Constancia')
 c.setAuthor('Dr. Alejandro Lenin Villalobos Rodríguez | AVICO® Salud')
 navy='#102957';blue='#175DB2';sky='#7CB4DD';mid='#365779';light='#C5DBEC';white='#FFFFFF'
 def txt(x,y,s,f='M',size=11,color=navy,align='center',track=0):
  f=fonts[f]
  size=min(size,655*size/max(1,pm.stringWidth(s,f,size)))
  w=pm.stringWidth(s,f,size)+track*(len(s)-1)
  if align=='center':x-=w/2
  if align=='right':x-=w
  assert x>0 and x+w<W,(s,w)
  t=c.beginText(x,H-y);t.setFont(f,size);t.setCharSpace(track);t.setFillColor(col(color));t.textOut(s);t.setCharSpace(0);c.drawText(t)
  return w
 def line(x,y,X,Y,color=light,w=.55):
  c.setLineWidth(w);c.setStrokeColor(col(color));c.line(x,H-y,X,H-Y)
 def fleur(x,y,r):
  c.saveState();c.translate(x,H-y)
  for k in range(13):
   c.rotate(360/13/13);c.setStrokeColor(col(['#ADCEE8','#85B2DE','#508AC5'][k%3]));c.setLineWidth(.24)
   p=c.beginPath()
   for j in range(521):
    a=j*2*pi/520;v=r*(.86+.12*cos(13*a)+.015*sin(26*a))
    (p.moveTo if not j else p.lineTo)(v*cos(a),v*sin(a))
   c.drawPath(p)
  c.restoreState()
 def edge():
  c.setFillColor(col(white));c.rect(0,0,W,H,fill=1,stroke=0)
  for i in range(2):
   c.saveState()
   if i:c.translate(W,H);c.rotate(180)
   for k in range(31):
    p=c.beginPath();p.moveTo(400+k*5,H+1);p.curveTo(573,H-5-1.3*k,738,H-17+1.8*k,795,H-111-2.2*k)
    c.setLineWidth(.36);c.setStrokeColor(col('#92BCE0'));c.drawPath(p)
   for j,color in enumerate([sky,blue,navy]):
    p=c.beginPath();p.moveTo(495+j*48,H+1);p.curveTo(630+j*28,H-36+j*15,745+j*14,H-7,793,H-110+j*21);p.lineTo(793,H+1);p.close()
    c.setFillColor(col(color));c.drawPath(p,fill=1,stroke=0)
   c.restoreState()
  for gap,clr,w in [(19,blue,.65),(23,light,.4)]:
   c.setLineWidth(w);c.setStrokeColor(col(clr));c.rect(gap,gap,W-2*gap,H-2*gap)
 def brand(x,y):
  txt(x,y,'AVICO','B',22,navy,'left',.2);txt(x+78,y-11,'®','B',8,navy);line(x+92,y-17,x+92,y+1,sky,1)
  txt(x+106,y-3,'SALUD','B',12,blue,'left',2.1)
 edge()
 brand(312,78)
 txt(396,119,'EDUCACIÓN MÉDICA CONTINUA','B',9.2,blue,track=2.8)
 txt(396,188,'Constancia','G',68)
 txt(396,214,'DE PARTICIPACIÓN','B',13,blue,track=3.8)
 line(185,209,277,209,sky);line(515,209,607,209,sky)
 txt(396,258,'AVICO® Salud otorga la presente constancia a','M',13,mid)
 txt(396,312,name,'G',42,navy)
 line(128,328,664,328,light,.85)
 txt(396,357,'por su participación en el curso especializado','M',13,mid)
 txt(396,395,'Hemorragia obstétrica','G',34,blue)
 txt(396,424,'Del Código Mater al control quirúrgico avanzado','R',23)
 txt(396,465,'Playa del Carmen, Quintana Roo, México   /   '+stamp(info),'M',10,mid)
 url=home+'/verificar/'+info['id']
 q=QrCodeWidget(url)
 x,y,X,Y=q.getBounds()
 z=75/(X-x)
 dr=Drawing(75,75,transform=[z,0,0,z,0,0]);dr.add(q)
 renderPDF.draw(dr,c,95,69)
 txt(132,553,info['folio'],'B',8)
 
 txt(396,543,'Dr. Alejandro Lenin Villalobos Rodríguez','B',11)
 txt(396,561,'Profesor del curso · Constancia digital','M',10,mid)
 fleur(657,510,47)
 c.setFillColor(col(white));c.setStrokeColor(col(blue));c.setLineWidth(.65);c.circle(657,H-510,33,stroke=1,fill=1)
 c.circle(657,H-510,30,stroke=1,fill=0)
 txt(657,501,'AVICO®','B',9,navy);line(641,506,673,506,sky)
 txt(657,516,'SALUD','B',6.7,blue,track=1.15);txt(657,528,stamp(info)[-4:],'M',7.4,navy,track=1.3)
 c.showPage()
 edge()
 txt(53,61,'AVICO® SALUD    /    EDUCACIÓN MÉDICA CONTINUA','B',8.2,blue,'left',1.25)
 txt(53,102,'Temario del curso','G',36,navy,'left')
 txt(53,125,'Hemorragia obstétrica. Del Código Mater al control quirúrgico avanzado','M',12,mid,'left')
 line(53,141,739,141,blue,.85);line(396,157,396,530,light)
 left=['Presentación del curso','Introducción a la hemorragia obstétrica','Mortalidad materna I. Panorama general','Mortalidad materna I (continuación). Factores clínicos, sociales e institucionales','Mortalidad materna II. Análisis de las causas de muerte','Mortalidad materna III. Oportunidades de prevención','Definición y clasificación de la hemorragia obstétrica','Factores de riesgo de hemorragia obstétrica','Subestimación y cuantificación de la pérdida sanguínea','Manejo activo del tercer periodo del trabajo de parto','Reconocimiento temprano del choque obstétrico','Abordaje inicial de la hemorragia posparto','Paquetes de intervenciones para la respuesta inicial','Tratamiento médico de la hemorragia posparto','Métodos hidrostáticos de taponamiento uterino','Control del sangrado mediante vacío intrauterino']
 right=['Pinzamiento transvaginal de las arterias uterinas mediante la técnica de Zea','Pasos quirúrgicos iniciales','Ligaduras vasculares','Suturas compresivas uterinas I y II','Complicaciones de las suturas compresivas uterinas','Suturas uterinas segmentarias','Otras técnicas de control vascular','Histerectomía obstétrica','Elección entre histerectomía total y subtotal','Indicaciones de histerectomía y análisis de casos clínicos','Cirugía de control de daños','Selladores hemostáticos en cirugía obstétrica en México','Código Mater 2.0 y triaje obstétrico','Hemostasia, coagulopatía y reanimación hemostática dirigida','Error médico y seguridad de la paciente','Algoritmo de respuesta crítica. De la activación del Código Mater al control definitivo del sangrado']
 def group(x,y,title,items,n):
  txt(x,y,title,'B',11.4,blue,'left')
  y+=21
  for j,v in enumerate(items,n):
   txt(x,y,'%02d'%j,'B',8.6,blue,'left')
   lines=['']
   for word in v.split():
    st=(lines[-1]+' '+word).strip()
    if pm.stringWidth(st,'Helvetica',9.65)>301:lines.append(word)
    else:lines[-1]=st
   for l in lines:txt(x+23,y,l,'M',9.65,navy,'left');y+=12.1
   y+=5.6
  
  return y
 a=group(53,167,'Fundamentos, riesgo y prevención',left[:10],1)
 group(53,a+12,'Reconocimiento y tratamiento inicial',left[10:],11)
 b=group(414,167,'Control vascular y tratamiento quirúrgico',right[:10],17)
 group(414,b+12,'Control de daños y seguridad de la paciente',right[10:],27)
 line(147,546,739,546,light)
 txt(739,566,'AVICO® Salud     /     Temario del curso','M',9,mid,'right')
 c.showPage();c.save()
 return buf.getvalue()
