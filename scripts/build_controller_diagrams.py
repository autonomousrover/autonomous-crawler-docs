"""Generate editable SVG and terminal CSV from the controller bench wiring record."""
import csv
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'controller/assets'
W = json.loads((ROOT/'controller/wiring.json').read_text())
OUT.mkdir(exist_ok=True)
GREEN='#17613e'; ORANGE='#ac5d08'; RED='#b52e32'; BLUE='#27608a'; GRAY='#4c5b53'

def start(width,height,title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}"><title>{html.escape(title)}</title><rect width="100%" height="100%" fill="#fff"/><style>text{{font-family:Arial,sans-serif;fill:#1b3025;font-size:18px}}.small{{font-size:15px}}.head{{font-weight:700;font-size:26px}}.mono{{font-family:monospace;font-size:15px}}</style>']

def text(s,x,y,lines,cls='',color=None):
    if not isinstance(lines,(list,tuple)):lines=[lines]
    s.append(f'<text x="{x}" y="{y}" class="{cls}"'+(f' style="fill:{color}"' if color else '')+'>')
    for i,line in enumerate(lines):s.append(f'<tspan x="{x}" dy="{0 if i==0 else 24}">{html.escape(str(line))}</tspan>')
    s.append('</text>')

def line(s,points,color=GRAY,width=2,dash=False):
    s.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in points)}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"'+(' stroke-dasharray="7 5"' if dash else '')+'/>')

def box(s,x,y,w,h,label,sub=()):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="#f1f6f0" stroke="#789781" stroke-width="2"/>')
    text(s,x+18,y+32,label,'head');text(s,x+18,y+61,sub,'small')

def ground(s,x,y):
    line(s,[(x,y),(x,y+10)]);line(s,[(x-12,y+10),(x+12,y+10)]);line(s,[(x-8,y+15),(x+8,y+15)]);line(s,[(x-4,y+20),(x+4,y+20)])

def save(s,name):
    (OUT/name).write_text(''.join(s)+ '</svg>\n')

s=start(1180,720,'Controller overview: separate power and command paths')
text(s,30,40,'ESP32 decides; ESC and servo do the electrical work.','head')
box(s,30,100,240,100,'Phone or laptop',['Local Wi-Fi control page','Not the public Pages site'])
box(s,365,100,285,140,'ESP32-S3',['Receives fresh commands','Bounds, ramps, stops','GPIO7 throttle / GPIO8 steer'])
box(s,745,100,215,140,'5 V buffer',['U1: AHCT125','Q1 + Q2 enable gate','Logic signals only'])
box(s,745,340,215,120,'Brushed ESC',['MB100-G2 candidate','Stock 180 motor retained'])
box(s,1010,100,145,140,'Servo',['Stock HX-M4K','Steers linkage'])
box(s,1010,340,145,120,'Motor',['Stock RC180','Drives gears'])
line(s,[(270,145),(365,145)],GREEN,3);text(s,280,126,'Wi-Fi','small',GREEN)
line(s,[(650,175),(745,175)],GREEN,3);text(s,659,155,'3.3 V','small',GREEN)
line(s,[(960,175),(1010,175)],GREEN,3);text(s,975,155,'S','small',GREEN)
line(s,[(855,240),(855,340)],ORANGE,3);text(s,870,285,['Throttle','signal'],'small',ORANGE)
line(s,[(960,400),(1010,400)],GRAY,5)
box(s,30,340,240,120,'2S vehicle pack',['Stock 750 mAh pack','7.4 V nominal / 8.4 V full'])
box(s,365,340,285,120,'Fuse + disconnect',['F1 + S1a: rated DC wiring','S1b also disables signals'])
line(s,[(270,400),(365,400)],RED,5);line(s,[(650,400),(745,400)],RED,5)
line(s,[(960,365),(980,365),(980,270),(1080,270),(1080,240)],RED,3);text(s,992,303,['6 V BEC','servo supply'],'small',RED)
box(s,30,555,285,105,'USB 5 V bench source',['Feeds DevKit 5V header + U1','DevKit USB connectors empty'])
line(s,[(315,590),(335,590),(335,270),(410,270),(410,240)],BLUE,3)
line(s,[(335,270),(715,270),(715,125),(745,125)],BLUE,3)
text(s,385,562,['All grounds share one reference.','Motor and servo returns go to the power hub, not through breadboard rails.','Keep pack positive, 6 V BEC and 5 V logic positive separate.'],'',GRAY)
text(s,30,699,'Proposal for the brushed Redcat Ascent-18 HS. Connector polarity, fuse and stop behavior still require bench checks.','small')
save(s,'controller-overview.svg')

s=start(1180,870,'Pin-level signal schematic with inhibited outputs and physical interlock')
text(s,30,38,'Two RC pulse outputs, with a disabled-by-default gate.','head')
line(s,[(220,85),(1050,85)],RED,3);text(s,730,73,'REGULATED +5 V ONLY','small',RED)
box(s,430,140,285,250,'U1: AHCT125N',['PDIP-14, notch toward top'])
text(s,448,220,['2: 1A      1Y: 3','5: 2A      2Y: 6'],'mono')
text(s,448,330,['1 + 4: /OE','7: GND    14: +5 V'],'mono')
line(s,[(570,85),(570,140)],RED);line(s,[(570,390),(570,420)]);ground(s,570,420)
text(s,30,210,'ESP GPIO7','',ORANGE);line(s,[(160,210),(430,210)],ORANGE,3)
text(s,30,260,'ESP GPIO8','',GREEN);line(s,[(160,260),(430,260)],GREEN,3)
for y,color,label in [(210,ORANGE,'ESC signal'),(260,GREEN,'HX-M4K signal')]:
    line(s,[(715,y),(780,y)],color,3);s.append(f'<rect x="780" y="{y-8}" width="55" height="16" fill="white" stroke="{color}" stroke-width="2"/>');line(s,[(835,y),(1040,y)],color,3);text(s,790,y-18,'220Ω','small');text(s,930,y-17,label,'small',color)
text(s,765,330,['10k output pull-down on EACH signal.','10k input pull-down on GPIO7 and GPIO8.','Connect signals to S only; power separately.'],'small')
# OE pull-up and the series NPN sinks.
line(s,[(220,85),(220,117)],RED);s.append('<rect x="212" y="117" width="16" height="50" fill="white" stroke="#4c5b53" stroke-width="2"/>');text(s,245,145,'R_OE 10k','small')
line(s,[(220,167),(220,340),(430,340)],BLUE,3);line(s,[(220,340),(220,457)],BLUE,3)
for y,name,role in [(485,'Q1','Firmware permit'),(650,'Q2','Physical interlock')]:
    s.append(f'<circle cx="220" cy="{y}" r="28" fill="white" stroke="#4c5b53" stroke-width="2"/>')
    line(s,[(205,y-17),(205,y+17)]);line(s,[(220,y-28),(220,y-22),(205,y-10)]);line(s,[(205,y+10),(220,y+22),(220,y+28)])
    line(s,[(213,y+15),(219,y+20),(211,y+21)])
    line(s,[(70,y),(110,y)]);s.append(f'<rect x="110" y="{y-8}" width="48" height="16" fill="white" stroke="#4c5b53" stroke-width="2"/>');line(s,[(158,y),(205,y)])
    text(s,260,y-5,f'{name}: 2N3904G');text(s,260,y+20,role,'small');text(s,111,y-17,'4.7k','small')
line(s,[(220,513),(220,622)],BLUE,3);line(s,[(220,678),(220,735)]);ground(s,220,735)
text(s,30,460,'GPIO9','small');text(s,30,624,'STOP_OK','small')
text(s,30,790,['S1b: ESP 3V3 → linked stop-switch contact → STOP_OK → ESP GPIO18.','STOP_OK has 10k to GND. Each NPN base has 100k to GND.','Q1 and Q2 must both conduct for /OE LOW. Open S1a removes ESC battery power.'],'small')
text(s,505,510,['Remaining U1 connections','14 → 5 V; 7 → GND','13 + 10 → 5 V (unused /OE HIGH)','12 + 9 → GND (unused inputs)','11 + 8 → no connection','100 nF from 14 to local GND'],'')
text(s,505,700,['No 5 V or 6 V goes into an ESP GPIO.','No GPIO drives the motor or powers the servo.','CSV and breadboard record specify every component.'],'small')
save(s,'signal-schematic.svg')

# Physical map. Rail endpoints mean any free, continuity-checked hole on that bus.
s=start(1180,1050,'Numbered breadboard placement for ESP32 controller signals')
text(s,30,38,'Breadboard layout: upper 40 rows of an 830-point board.','head')
text(s,30,70,'ESP32 sits beside the board. A–E and F–J form separate five-hole strips on each row.','small')
s.append('<rect x="175" y="105" width="415" height="820" rx="12" fill="#f4f3eb" stroke="#c4c6bd"/>')
xs={c:280+i*20 for i,c in enumerate('ABCDE')}|{c:450+i*20 for i,c in enumerate('FGHIJ')}
def pos(h,ydefault=0):
    if h=='5V':return 205,ydefault
    if h=='GND':return 235,ydefault
    return xs[h[0]],150+(int(h[1:])-1)*18
for x,col,label in [(205,RED,'5V'),(235,GRAY,'GND')]:line(s,[(x,140),(x,873)],col,3);text(s,x-12,125,label,'small',col)
for c,x in xs.items():text(s,x-5,125,c,'small')
for row in range(1,41):
    y=150+(row-1)*18
    text(s,547,y+4,row,'mono')
    for x in xs.values():s.append(f'<circle cx="{x}" cy="{y}" r="3.3" fill="#c7c8bf"/>')
    for x in (205,235):s.append(f'<circle cx="{x}" cy="{y}" r="3.3" fill="#d1c5be"/>')
text(s,376,915,'center gap','small')
# Internal jumpers first, with endpoint dots. Crossings without dots are not joins.
external=[]
for i,j in enumerate(W['jumpers']):
    a,b=j['from'],j['to']
    if not (a in ('5V','GND') or (a[0] in xs and a[1:].isdigit())) or not (b in ('5V','GND') or (b[0] in xs and b[1:].isdigit())):
        external.append(j);continue
    aa=pos(a,pos(b)[1]);bb=pos(b,aa[1]);color=RED if a=='5V' or b=='5V' else GRAY if a=='GND' or b=='GND' else BLUE
    line(s,[aa,bb],color,2)
    for x,y in [aa,bb]:s.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{color}"/>')
# Resistor locations are diagrammatic bodies; leads terminate at the exact marked holes.
for i,c in enumerate(W['components']):
    if c['id']=='U1' or c['id'].startswith('Q'):continue
    a,b=list(c['pins'].values());aa=pos(a);bb=pos(b,aa[1]);line(s,[aa,bb],'#976936',2)
    mx=(aa[0]+bb[0])/2;my=(aa[1]+bb[1])/2
    s.append(f'<rect x="{mx-8}" y="{my-4}" width="16" height="8" fill="#e8d8b3" stroke="#976936"/>')
    for x,y in [aa,bb]:s.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#976936"/>')
# DIP and named transistor terminals.
y1=pos('E10')[1];y7=pos('E16')[1]
s.append(f'<rect x="382" y="{y1-10}" width="46" height="{y7-y1+20}" rx="3" fill="#26362e"/>')
s.append(f'<path d="M395 {y1-10} a10 10 0 0 0 20 0" fill="#c3d1c4"/>')
text(s,390,y1+53,'U1','small', '#fff')
for pin,h in W['components'][0]['pins'].items():
    x,y=pos(h);endx=382 if x<400 else 428;line(s,[(x,y),(endx,y)],GRAY,3);text(s,365 if x<400 else 433,y+4,pin,'mono')
for q in ('Q1','Q2'):
    c=next(c for c in W['components'] if c['id']==q)
    for pin,h in c['pins'].items():
        x,y=pos(h);line(s,[(x,y),(400,y)],BLUE,2);text(s,408,y+5,pin,'small')
    text(s,595,pos(c['pins']['C'])[1]+5,q,'small')
external_rows={}
for j in external:
    h=j['to'] if j['to'][0] in xs and j['to'][1:].isdigit() else j['from'];other=j['from'] if h==j['to'] else j['to']
    if h not in ('5V','GND') and h[0] in xs:
        x,y=pos(h);color=ORANGE if 'ESC' in other or other=='ESP7' else GREEN if 'SERVO' in other or other=='ESP8' else BLUE
        line(s,[(90,y),(x,y)],color,2);external_rows.setdefault(y,[]).append((other,color))
for y,labels in external_rows.items():text(s,10,y-7,' / '.join(x[0] for x in labels),'small',labels[0][1])
# A right-hand construction key is kept outside the placement diagram.
text(s,675,145,'Read this with the wiring CSV.','head')
notes=[('U1 placement',['Notch up. E10 = pin 1. F10 = pin 14.','Pins 1–7 descend on the left;','pins 14–8 descend on the right.']),('Power rails',['Red: regulated +5 V. Dark: GND.','No 6 V BEC or vehicle-pack rail here.','Bridge any rail break after measuring.']),('Transistors',['C/B/E labels are terminal functions.','Q1: E22 / E23 / E24.','Q2: E28 / E29 / E30.','Form leads to separate rows; verify pinout.']),('Wire and resistor details',['Every jumper and lead is in wiring.csv.','Rail endpoints use free holes on that bus.','Crossing lines do not connect.','Only row strips and wire endpoints join.']),('Off-board power',['6 V BEC → servo + directly.','Motor and servo returns → ground hub.','5 V source → DevKit 5V header + rail.','DevKit USB ports remain unpowered.'])]
y=190
for title,body in notes:text(s,675,y,title);text(s,675,y+28,body,'small');y+=155
text(s,30,978,'This is a signal breadboard for lifted-wheel tests, not a vibration-resistant vehicle installation.','small')
text(s,30,1007,'Q1/Q2 bodies and resistor leads are drawn schematically; terminal holes are exact. Verify continuity before power.','small')
save(s,'breadboard.svg')

with (OUT/'wiring.csv').open('w',newline='') as f:
    writer=csv.writer(f,lineterminator="\n");writer.writerow(['ID','Part / purpose','Terminal','Hole or destination'])
    for c in W['components']:
        for pin,h in c['pins'].items():writer.writerow([c['id'],c['value'],pin,h])
    for j in W['jumpers']:writer.writerow([j['id'],j['purpose'],j['from'],j['to']])
    for i,j in enumerate(W['external_harness'],1):writer.writerow([f'EXT{i}',j['purpose'],j['from'],j['to']])
print('Generated overview, signal schematic, breadboard map and wiring CSV.')
