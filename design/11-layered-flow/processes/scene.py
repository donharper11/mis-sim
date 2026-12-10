"""Draws the 2D floor plans for the process walks (one SVG per process) and the moving parts.
Run: python3 scene.py  → p2p-scene.svg, o2c-scene.svg, movers.json here, and copies them with the
process JSON into frontend/src/learning/processes (the live app). Re-run after editing a process JSON."""
import json
UC={'OP':'#E56910','PR':'#0C66E4','IL':'#1F845A','FI':'#6E5DC6','':'#626F86'}
o=[]
A=o.append
def person(x,y,c,coat=None):
    A(f'<path d="M{x-9} {y+24}q0-15 9-15q9 0 9 15z" fill="{coat or c}" stroke="{c}" stroke-width="1.5"></path><circle cx="{x}" cy="{y}" r="6" fill="#F3D2B3" stroke="#9C7A5B" stroke-width=".8"></circle><path d="M{x-6} {y-1}q1-7 6-7q5 0 6 7q-2-3-6-3q-4 0-6 3z" fill="#4A3B2F"></path>')
def desk(x,y,w=60,screen=True):
    if screen: A(f'<rect x="{x+w/2-10}" y="{y-17}" width="20" height="14" rx="1.5" fill="#2C3E5D"></rect><rect x="{x+w/2-8}" y="{y-15}" width="16" height="10" fill="#9DD9EE"></rect><rect x="{x+w/2-2}" y="{y-3}" width="4" height="3" fill="#2C3E5D"></rect>')
    A(f'<rect x="{x}" y="{y}" width="{w}" height="6" rx="1" fill="#C9A97E" stroke="#9C7A5B" stroke-width=".8"></rect><rect x="{x+3}" y="{y+6}" width="3" height="14" fill="#9C7A5B"></rect><rect x="{x+w-6}" y="{y+6}" width="3" height="14" fill="#9C7A5B"></rect>')
def worker_desk(x,y,c,paper=False):
    person(x+12,y-14,c); desk(x,y)
    if paper: A(f'<rect x="{x+42}" y="{y-6}" width="12" height="6" fill="#fff" stroke="#A5ADBA" stroke-width=".6"></rect><rect x="{x+43}" y="{y-9}" width="12" height="3" fill="#fff" stroke="#A5ADBA" stroke-width=".6"></rect>')
def drum(x,y,c='#44546F'):
    A(f'<rect x="{x}" y="{y}" width="13" height="17" rx="2" fill="{c}"></rect><ellipse cx="{x+6.5}" cy="{y}" rx="6.5" ry="2.2" fill="#8590A2"></ellipse><line x1="{x}" y1="{y+6}" x2="{x+13}" y2="{y+6}" stroke="#2C3E5D" stroke-width=".8"></line><line x1="{x}" y1="{y+11}" x2="{x+13}" y2="{y+11}" stroke="#2C3E5D" stroke-width=".8"></line>')
def pallet(x,y,w):
    A(f'<rect x="{x}" y="{y}" width="{w}" height="4" fill="#B08455"></rect><rect x="{x+2}" y="{y+4}" width="4" height="3" fill="#8A6239"></rect><rect x="{x+w/2-2}" y="{y+4}" width="4" height="3" fill="#8A6239"></rect><rect x="{x+w-6}" y="{y+4}" width="4" height="3" fill="#8A6239"></rect>')
def rack(x,y,w,rows=3):
    for r in range(rows):
        yy=y+r*22
        for i,bx in enumerate(range(x+4,x+w-12,15)):
            col=['#D9A45B','#C7864A','#E2B979','#B5915E'][(i+r)%4]
            A(f'<rect x="{bx}" y="{yy+6}" width="12" height="11" fill="{col}" stroke="#8A6239" stroke-width=".6"></rect>')
        A(f'<rect x="{x}" y="{yy+17}" width="{w}" height="3" fill="#E56910"></rect>')
    A(f'<rect x="{x}" y="{y}" width="3" height="{rows*22}" fill="#2C3E5D"></rect><rect x="{x+w-3}" y="{y}" width="3" height="{rows*22}" fill="#2C3E5D"></rect>')
def forklift(x=0,y=0):
    A(f'<rect x="{x}" y="{y}" width="24" height="14" rx="2" fill="#F5CD47" stroke="#946F00" stroke-width=".8"></rect><rect x="{x+3}" y="{y-12}" width="14" height="12" fill="none" stroke="#2C3E5D" stroke-width="1.5"></rect><line x1="{x-4}" y1="{y-16}" x2="{x-4}" y2="{y+14}" stroke="#2C3E5D" stroke-width="2"></line><line x1="{x-14}" y1="{y+12}" x2="{x-4}" y2="{y+12}" stroke="#2C3E5D" stroke-width="2"></line><circle cx="{x+5}" cy="{y+15}" r="4" fill="#172B4D"></circle><circle cx="{x+19}" cy="{y+15}" r="4" fill="#172B4D"></circle>')
def label(x,y,t,c,size=12):
    A(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="700" fill="{c}" letter-spacing=".4">{t}</text>')


import os
HERE=os.path.dirname(os.path.abspath(__file__))
APP=os.path.join(HERE,'../../../frontend/src/learning/processes')  # the live app's copy
import shutil
UC.update({'SM':'#CA3521','OL':'#1F845A','TC':'#1D7F8C','SV':'#AE4787'})

def common(D, strip=True):
    A('<rect x="0" y="0" width="1000" height="440" fill="#EEF1F4"></rect>')
    A('<rect x="772" y="18" width="218" height="160" rx="8" fill="#E6F2E1"></rect>')  # outside grass
    A('<rect x="772" y="148" width="218" height="20" fill="#C1C7D0"></rect><line x1="780" y1="158" x2="985" y2="158" stroke="#fff" stroke-width="2" stroke-dasharray="10 8"></line>')  # road
    A('<rect x="20" y="178" width="745" height="44" fill="#E2E5EA"></rect><line x1="30" y1="200" x2="760" y2="200" stroke="#F5CD47" stroke-width="2" stroke-dasharray="14 10"></line>')
    label(32,214,'CORRIDOR','#8590A2',10)
    for z in D['zones']:
        x,y,w,h=z['x']*10,z['y']*4.4,z['w']*10,z['h']*4.4
        c=UC[z['unit']]
        if z.get('outside'):
            A(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="none" stroke="#8590A2" stroke-width="1.5" stroke-dasharray="6 4"></rect>')
        else:
            floor='#FBFBFC' if y<100 else '#F1F2F0'
            A(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{floor}" stroke="#44546F" stroke-width="3.5"></rect>')
            dy=y+h if y<100 else y
            dx=z['door']*10 if 'door' in z else x+w/2
            A(f'<rect x="{dx-16}" y="{dy-3}" width="32" height="6" fill="#E2E5EA"></rect>')
        A(f'<rect x="{x+8}" y="{y+8}" width="{len(z["label"])*7.4+14}" height="18" rx="3" fill="#fff" stroke="{c}" stroke-width="1"></rect>')
        label(x+15,y+21,z['label'].upper(),c,10.5)
    if strip:
        A('<rect x="10" y="448" width="980" height="106" rx="6" fill="#E4E7EB"></rect>')
        label(22,462,'QUELLIS SYSTEMS · WHERE THE DATA GOES','#44546F',10)

def name(x,y,t): A(f'<text x="{x}" y="{y}" font-size="9" fill="#44546F">{t}</text>')

def crate(x,y,c='#CCE0FF',s='#0055CC'):
    A(f'<rect x="{x}" y="{y}" width="14" height="14" rx="1.5" fill="{c}" stroke="{s}" stroke-width="1"></rect><rect x="{x+3}" y="{y+5}" width="7" height="4" fill="none" stroke="{s}" stroke-width="1"></rect><rect x="{x+10}" y="{y+6}" width="1.6" height="2" fill="{s}"></rect>')

def dock_door(label_txt):
    A('<rect x="893" y="225" width="64" height="8" fill="#EEF1F4"></rect>'+''.join(f'<rect x="{893+i*8}" y="225" width="4" height="3" fill="#F5CD47"></rect>' for i in range(8)))
    A(f'<text x="856" y="245" font-size="8" font-weight="700" fill="#626F86">{label_txt} →</text>')

def deco_P2P():
    # Planning office (30-250 x, 35-167 y); pin at 140,110
    A('<rect x="190" y="44" width="52" height="36" fill="#fff" stroke="#8590A2"></rect><polyline points="194,74 204,66 214,70 224,58 236,52" fill="none" stroke="#E56910" stroke-width="2"></polyline>')
    worker_desk(42,138,UC['OP'],True); A('<text x="40" y="104" font-size="9" fill="#44546F">Kofi</text>')
    worker_desk(180,138,UC['OP'])
    # Procurement 280-500; pin 390,110
    worker_desk(292,138,UC['PR'],True); A('<text x="290" y="104" font-size="9" fill="#44546F">Tomás</text>')
    worker_desk(430,138,UC['PR']); A('<text x="430" y="104" font-size="9" fill="#44546F">Mei Lin</text>')
    A('<rect x="462" y="44" width="28" height="44" fill="#A5ADBA" stroke="#626F86"></rect>'+''.join(f'<rect x="465" y="{48+i*13}" width="22" height="10" fill="#C1C7D0"></rect><rect x="473" y="{52+i*13}" width="6" height="2" fill="#44546F"></rect>' for i in range(3)))
    # Finance 530-750; pins 640,110 and 640,145
    worker_desk(545,138,UC['FI'],True); A('<text x="543" y="104" font-size="9" fill="#44546F">Wen</text>')
    worker_desk(680,138,UC['FI'])
    for i in range(9): A(f'<rect x="{705+(i%2)}" y="{88-i*4}" width="26" height="4" fill="#fff" stroke="#A5ADBA" stroke-width=".7"></rect>')
    A('<text x="700" y="106" font-size="9" font-weight="700" fill="#AE2E24">212 invoices</text>')
    # Supplier plant 780-970; pin 870,110
    A('<path d="M792 128V92l16 -12v12l16 -12v12l16 -12v12l16 -12v48z" fill="#DCDFE4" stroke="#626F86" stroke-width="1.2"></path><rect x="838" y="76" width="9" height="16" fill="#8590A2"></rect><circle cx="851" cy="71" r="4" fill="#DCDFE4"></circle><circle cx="859" cy="68" r="4.5" fill="#EBECF0"></circle><rect x="794" y="110" width="60" height="12" fill="#fff" stroke="#626F86" stroke-width=".8"></rect>')
    A('<text x="797" y="119.5" font-size="7.5" font-weight="700" fill="#44546F">LITHIUM ANDES</text>')
    person(948,100,'#626F86'); A('<text x="925" y="138" font-size="9" fill="#44546F">sales desk</text>')
    # Dock 660-970 x, 229-405 y; pin 820,317
    dock_door('DOOR 1')
    pallet(690,372,52)
    pallet(760,372,52)  # drums on these pallets are animated in the page
    A('<text x="700" y="398" font-size="9" fill="#44546F">6 drums · lot L-88</text>')
    person(870,348,UC['IL']); A('<rect x="878" y="354" width="9" height="12" fill="#fff" stroke="#626F86"></rect><text x="855" y="394" font-size="9" fill="#44546F">Jun</text>')
    # QC lab 360-620 x; pin 490,317
    A('<g transform="translate(40 6)">');A('<rect x="378" y="262" width="120" height="7" fill="#DCDFE4" stroke="#8590A2"></rect><rect x="382" y="269" width="4" height="22" fill="#8590A2"></rect><rect x="490" y="269" width="4" height="22" fill="#8590A2"></rect>')
    A('<path d="M398 262l3-10v-8h6v8l3 10z" fill="#9DD9EE" stroke="#44546F"></path><path d="M420 262h14v-4h-4l2-12h-3l-4 10h-5z" fill="#44546F"></path><rect x="446" y="248" width="8" height="14" fill="#E9F2FF" stroke="#44546F"></rect><rect x="458" y="252" width="8" height="10" fill="#DCFFF1" stroke="#44546F"></rect>');A('</g>')
    person(560,262,UC['OP'],'#fff'); A('<text x="550" y="300" font-size="9" fill="#44546F">Lena</text>')
    A('<rect x="378" y="380" width="40" height="6" fill="#626F86"></rect>'); drum(391,362)
    A('<rect x="520" y="340" width="70" height="46" fill="#fff" stroke="#8590A2"></rect><text x="526" y="354" font-size="8" font-weight="700" fill="#44546F">QC BINDER</text>'+''.join(f'<line x1="526" y1="{360+i*6}" x2="582" y2="{360+i*6}" stroke="#C1C7D0"></line>' for i in range(4)))
    # Stores 30-320 x; pin 170,317
    rack(44,250,100); rack(214,250,96)
    drum(240,370); drum(256,370); pallet(236,387,40)
    A('<rect x="44" y="330" width="60" height="22" fill="#fff" stroke="#8590A2"></rect><text x="49" y="344" font-size="8" fill="#44546F">PC · stock DB</text>')

def deco_O2C():
    SM,OP,OL,FI=UC['SM'],UC['OP'],UC['OL'],UC['FI']
    # Sales office 30-250; pins 100,110 and 200,110
    A('<rect x="150" y="44" width="56" height="34" fill="#fff" stroke="#8590A2"></rect><text x="154" y="54" font-size="7" font-weight="700" fill="#44546F">Q2 PIPELINE</text>'+''.join(f'<rect x="156" y="{58+i*6}" width="{[40,28,18][i]}" height="4" fill="{SM}" opacity=".7"></rect>' for i in range(3)))
    worker_desk(36,138,SM,True); name(34,104,'Sam')
    worker_desk(158,138,SM,True); name(156,104,'Nina')
    name(100,160,'')
    # Planning office 280-500; pin 390,110
    A('<rect x="420" y="44" width="70" height="40" fill="#fff" stroke="#8590A2"></rect><text x="424" y="54" font-size="7" font-weight="700" fill="#44546F">LINE 2 SCHEDULE</text>')
    for i,(a,b,c) in enumerate([(424,60,OP),(424,48,'#8590A2'),(424,30,OP)]): A(f'<rect x="{a}" y="{60+i*7}" width="{b}" height="5" fill="{c}" opacity=".75"></rect>')
    worker_desk(292,138,OP,True); name(290,104,'Kofi')
    # Finance office 530-750; pins 640,110 and 640,145
    worker_desk(545,138,FI,True); name(543,104,'Ana')
    worker_desk(680,138,FI)
    for i in range(4): A(f'<rect x="{700+i*3}" y="{60+i*5}" width="30" height="18" fill="#fff" stroke="#A5ADBA" stroke-width=".7"></rect>')
    A('<text x="696" y="106" font-size="9" font-weight="700" fill="#AE2E24">$12,767 ?</text>')
    # Customer: Voltway 780-970; pin 900,110
    A('<rect x="792" y="84" width="70" height="44" rx="2" fill="#DCDFE4" stroke="#626F86" stroke-width="1.2"></rect><rect x="798" y="92" width="58" height="12" fill="#fff" stroke="#626F86" stroke-width=".8"></rect><text x="806" y="101.5" font-size="8" font-weight="800" fill="#1F845A">VOLTWAY</text>')
    A('<circle cx="810" cy="120" r="4" fill="none" stroke="#44546F" stroke-width="1.5"></circle><circle cx="830" cy="120" r="4" fill="none" stroke="#44546F" stroke-width="1.5"></circle><path d="M810 120h12l6-9h4" fill="none" stroke="#44546F" stroke-width="1.5"></path>')
    person(948,100,'#626F86'); name(930,138,'buyer')
    # Line 2 30-360 x, 229-405 y; pin 190,317
    A('<rect x="48" y="300" width="296" height="10" rx="3" fill="#8590A2"></rect>'+''.join(f'<circle cx="{56+i*16}" cy="305" r="2.5" fill="#C1C7D0"></circle>' for i in range(18)))
    for x0 in (90,150):
        A(f'<rect x="{x0}" y="282" width="12" height="18" fill="#626F86"></rect><path d="M{x0+6} 282l10 -16l12 6" fill="none" stroke="#E56910" stroke-width="4" stroke-linecap="round"></path><circle cx="{x0+28}" cy="272" r="3" fill="#44546F"></circle>')
    for i in range(5): crate(60+i*12 if i<3 else 210+i*14,286,'#E9F2FF','#626F86')
    A('<rect x="282" y="258" width="50" height="40" rx="2" fill="#fff" stroke="#44546F"></rect><text x="287" y="272" font-size="7.5" font-weight="700" fill="#44546F">END-OF-LINE</text><text x="300" y="283" font-size="7.5" font-weight="700" fill="#44546F">TEST</text><circle cx="321" cy="290" r="3" fill="#1F845A"></circle><circle cx="311" cy="290" r="3" fill="#C9372C"></circle>')
    person(250,262,OP); name(238,300,'')
    name(232,252,'Ravi')
    pallet(196,387,132); pallet(54,387,24); A('<text x="46" y="400" font-size="8" font-weight="700" fill="#AE2E24">REWORK</text>')
    # Finished goods store 390-650; pin 520,317
    rack(404,250,108,2); rack(548,250,90,2)
    pallet(416,387,70); A('<text x="416" y="400" font-size="8" fill="#44546F">QP-48 packs</text>')
    person(580,350,OL); A('<rect x="588" y="356" width="9" height="12" fill="#fff" stroke="#626F86"></rect>'); name(570,394,'Luis')
    # Shipping dock 680-970; pin 820,317
    dock_door('DOOR 2')
    pallet(696,387,70); A('<text x="696" y="400" font-size="8" fill="#44546F">staging</text>')
    person(960-30,372,OL); A('<rect x="938" y="378" width="9" height="12" fill="#fff" stroke="#626F86"></rect>'); name(915,416,'Aisha')
    A('<rect x="790" y="372" width="40" height="22" fill="#FFF7D6" stroke="#B38600"></rect><text x="793" y="381" font-size="6.5" font-weight="700" fill="#7F5F01">UN3480</text><text x="793" y="390" font-size="6.5" font-weight="700" fill="#7F5F01">CLASS 9</text>')

def deco_PTP():
    OP, TC = UC['OP'], UC['TC']
    A('<rect x="150" y="44" width="78" height="40" fill="#fff" stroke="#8590A2"></rect><text x="156" y="58" font-size="8" font-weight="700" fill="#44546F">YIELD 96%</text><text x="156" y="74" font-size="8" fill="#AE2E24">line is at 88%</text>')
    worker_desk(42, 138, OP, True); name(40, 104, 'Kofi')
    worker_desk(292, 138, TC, True); name(290, 104, 'Sofia')
    A('<rect x="420" y="46" width="52" height="62" rx="2" fill="#1B3A4B"></rect><rect x="426" y="54" width="40" height="16" fill="#0B2E24"></rect><text x="432" y="65" font-size="8" fill="#7DFFB3">R-14</text><text x="428" y="90" font-size="7" fill="#F5CD47">BATCH ----</text>')
    name(424, 120, 'PLC')
    worker_desk(545, 138, OP, True); name(543, 104, 'Lena')
    A('<rect x="680" y="48" width="58" height="42" fill="#fff" stroke="#8590A2"></rect><text x="686" y="64" font-size="8" font-weight="700" fill="#44546F">QC BINDER</text><text x="686" y="80" font-size="8" fill="#44546F">no serial</text>')
    A('<rect x="48" y="300" width="540" height="10" rx="3" fill="#8590A2"></rect>' + ''.join(f'<circle cx="{64+i*28}" cy="305" r="3" fill="#C1C7D0"></circle>' for i in range(18)))
    person(150, 268, OP); name(138, 256, 'Ravi')
    A('<rect x="360" y="248" width="78" height="36" fill="#FFF7D6" stroke="#B38600"></rect><text x="366" y="262" font-size="8" font-weight="700" fill="#7F5F01">NIGHT BOOK</text><text x="366" y="276" font-size="8" fill="#7F5F01">190 failed</text>')
    name(360, 298, 'D. Cole')

def deco_I2R():
    SV, OP = UC['SV'], UC['OP']
    worker_desk(42, 138, SV, True); name(40, 104, 'Noor')
    A('<rect x="150" y="46" width="72" height="42" fill="#fff" stroke="#8590A2"></rect><text x="156" y="62" font-size="8" font-weight="700" fill="#44546F">CL-118</text><text x="156" y="78" font-size="8" fill="#AE2E24">owner blank</text>')
    worker_desk(300, 138, SV, True); name(298, 104, 'inbox only')
    A('<rect x="800" y="78" width="78" height="46" rx="2" fill="#DCDFE4" stroke="#626F86"></rect><text x="812" y="106" font-size="9" font-weight="800" fill="#1F845A">VOLTWAY</text>')
    person(910, 100, '#626F86'); name(896, 138, 'Ines')
    A('<rect x="48" y="300" width="250" height="10" rx="3" fill="#8590A2"></rect>')
    person(140, 268, OP); name(128, 256, 'Ravi')
    A('<rect x="230" y="248" width="58" height="44" rx="2" fill="#1B3A4B"></rect><text x="236" y="274" font-size="7" fill="#F5CD47">BATCH ----</text>')
    worker_desk(470, 330, OP, True); name(468, 300, 'Lena')
    A('<rect x="600" y="300" width="46" height="28" fill="#FFECEB" stroke="#AE2E24"></rect><text x="606" y="318" font-size="8" fill="#AE2E24">3 held</text>')

DECOS = (('p2p', deco_P2P), ('ptp', deco_PTP), ('o2c', deco_O2C), ('i2r', deco_I2R))
for pid, deco in DECOS:
    o.clear(); D = json.load(open(os.path.join(HERE, pid + '.json'))); common(D); deco()
    dests = [HERE] + ([APP] if os.path.isdir(APP) else [])
    for d in dests:
        open(os.path.join(d, pid + '-scene.svg'), 'w').write(''.join(o))
    print(pid, len(''.join(o)))
# moving parts, drawn at the origin; the page moves them with CSS transforms
def truck():
    return ('<rect x="-45" y="-16" width="66" height="32" rx="2" fill="#fff" stroke="#44546F" stroke-width="1.5"></rect><rect x="-45" y="-3" width="66" height="6" fill="#1F845A"></rect>'
            '<rect x="23" y="-15" width="22" height="30" rx="4" fill="#0C66E4"></rect><rect x="37" y="-12" width="5" height="24" rx="1" fill="#9DD9EE"></rect>'
            '<rect x="-40" y="-19" width="12" height="3" fill="#172B4D"></rect><rect x="-40" y="16" width="12" height="3" fill="#172B4D"></rect><rect x="-12" y="-19" width="12" height="3" fill="#172B4D"></rect><rect x="-12" y="16" width="12" height="3" fill="#172B4D"></rect><rect x="30" y="-18" width="10" height="3" fill="#172B4D"></rect><rect x="30" y="15" width="10" height="3" fill="#172B4D"></rect>')
o.clear(); forklift(0,0); fk=''.join(o)
o.clear(); drum(0,0); dr=''.join(o)
o.clear(); crate(0,0); cr=''.join(o)
o.clear(); crate(0,0,'#FFECEB','#C9372C'); bad=''.join(o)
open(os.path.join(HERE,'movers.json'),'w').write(json.dumps({'truck':truck(),'forklift':fk,'drum':dr,'crate':cr,'bad':bad}))
if os.path.isdir(APP):
    for f in ('movers.json','p2p.json','o2c.json','ptp.json','i2r.json'): shutil.copy(os.path.join(HERE,f), APP)
