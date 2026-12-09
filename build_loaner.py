#!/usr/bin/env python3
"""Build the native, unsigned Loaner shortcut. No third-party actions."""
import plistlib,uuid,copy,pathlib,re,base64,io,json
from PIL import Image,ImageDraw
ROOT=pathlib.Path(__file__).resolve().parent
# The exported template supplies app/client metadata and a tested reminder schema.
assets=json.loads((ROOT/'build-assets.json').read_text())
template=assets['metadata']
BUILD=100
PATH='Loaner.json'
MANIFEST='https://raw.githubusercontent.com/surfkraken/Loaner/main/latest.json'
out=[]
def uid():return str(uuid.uuid4()).upper()
def act(k,**d):
 return {'WFWorkflowActionIdentifier':k if k.startswith('com.') else 'is.workflow.actions.'+k,'WFWorkflowActionParameters':d}
def add(k,**d):out.append(act(k,**d))
def ref(i,n):return {'Type':'ActionOutput','OutputUUID':i,'OutputName':n}
def var(n):return {'Type':'Variable','VariableName':n}
def att(r):return {'Value':r,'WFSerializationType':'WFTextTokenAttachment'}
def tok(s,*rs):
 ix=[len(s[:i].encode('utf-16-le'))//2 for i,c in enumerate(s) if c=='\ufffc'];assert len(ix)==len(rs)
 return {'Value':{'string':s,'attachmentsByRange':{f'{{{i}, 1}}':r for i,r in zip(ix,rs)}},'WFSerializationType':'WFTextTokenString'}
def one(r):return tok('\ufffc',r)
def call(k,n,**d):
 u=uid();add(k,UUID=u,**d);return ref(u,n)
def text(s,*rs):return call('gettext','Text',WFTextActionText=tok(s,*rs) if rs else s)
def setvar(n,r):add('setvariable',WFVariableName=n,WFInput=att(r))
def start_if(r,code=100,value=None):
 g=uid();d={'WFControlFlowMode':0,'GroupingIdentifier':g,'WFInput':{'Type':'Variable','Variable':att(r)},'WFCondition':code}
 if value is not None:d['WFNumberValue' if code in (0,1,2,3) else 'WFConditionalActionString']=value if isinstance(value,str) else one(value)
 add('conditional',**d);return g
def otherwise(g):add('conditional',WFControlFlowMode=1,GroupingIdentifier=g)
def end(g):add('conditional',WFControlFlowMode=2,GroupingIdentifier=g,UUID=uid())
def repeat(r):
 g=uid();add('repeat.each',WFControlFlowMode=0,GroupingIdentifier=g,WFInput=att(r));return g
def endrepeat(g):add('repeat.each',WFControlFlowMode=2,GroupingIdentifier=g,UUID=uid())
def alert(title,msg,*rs):add('alert',WFAlertActionTitle=title,WFAlertActionMessage=tok(msg,*rs) if rs else msg,WFAlertActionCancelButtonShown=False)
def dictionary(r):return call('detect.dictionary','Dictionary',WFInput=att(r))
def value(d,key=None,which='Value'):
 args={'WFInput':att(d),'WFGetDictionaryValueType':which}
 if which=='Value':args['WFDictionaryKey']=key if isinstance(key,str) else one(key)
 return call('getvalueforkey','Dictionary Value',**args)
def setvalue(d,key,val):
 return call('setvalueforkey','Dictionary',WFDictionary=att(d),WFDictionaryKey=key if isinstance(key,str) else one(key),WFDictionaryValue=val if isinstance(val,str) else one(val))
def match(r,pattern):return call('text.match','Matches',text=one(r),WFMatchTextPattern=pattern,WFMatchTextCaseSensitive=True)
def replace(r,find,new,regex=False):
 return call('text.replace','Updated Text',WFInput=one(r),WFReplaceTextFind=find,WFReplaceTextReplace=new,WFReplaceTextRegularExpression=regex,WFReplaceTextCaseSensitive=True)
def combine(r):return call('text.combine','Combined Text',text=att(r),WFTextSeparator='New Lines')
def count(r):return call('count','Count',WFInput=att(r),Input=att(r),WFCountType='Items')
def fileget():return call('documentpicker.open','File',WFGetFilePath=PATH,WFFileErrorIfNotFound=False,WFShowDocumentPicker=False,WFFileStorageService='iCloud Drive')
def readtext(r):return call('detect.text','Text',WFInput=att(r))
def save(r):
 # Convert dictionary to JSON text, explicitly name the file, then overwrite only on data commits.
 js=readtext(r)
 named=call('setitemname','Renamed Item',WFName=PATH,WFInput=att(js),WFDontIncludeFileExtension=False)
 return call('documentpicker.save','Saved File',WFInput=att(named),WFAskWhereToSave=False,WFFileDestinationPath=PATH,WFSaveFileOverwrite=True,WFFileStorageService='iCloud Drive')
def fmt(r,pattern):
 return call('format.date','Formatted Date',WFDate=one(r),WFDateFormatStyle='Custom',WFDateFormat=pattern)
def choice(r,prompt):return call('choosefromlist','Chosen Item',WFInput=att(r),WFChooseFromListActionPrompt=prompt,WFChooseFromListActionSelectMultiple=False)
def openurl(url):
 r=call('url','URL',WFURLActionURL=url if isinstance(url,str) else one(url))
 add('openurl',WFInput=att(r))
def logo_b64():
 im=Image.open(ROOT/'assets/loaner-logo.png').convert('RGB').resize((128,128),Image.Resampling.LANCZOS);b=io.BytesIO();im.save(b,'JPEG',quality=91);return base64.b64encode(b.getvalue()).decode()
# Icons from the previously tested vCard workflow, with one matching new settings gear.
photos=copy.deepcopy(assets['photos'])
def gear():
 im=Image.new('RGB',(128,128),(25,32,44));d=ImageDraw.Draw(im);d.ellipse((10,10,118,118),fill=(43,53,70),outline=(147,255,0),width=3)
 import math
 pts=[]
 for i in range(32):
  a=2*math.pi*i/32;rad=39 if i%4 in (0,1) else 29;pts.append((64+rad*math.cos(a),64+rad*math.sin(a)))
 d.polygon(pts,fill=(224,232,241));d.ellipse((46,46,82,82),fill=(43,53,70));b=io.BytesIO();im.save(b,'JPEG',quality=90);return base64.b64encode(b.getvalue()).decode()
photos['Settings']=gear();photos['Report']=photos['View Items Loaned'];photos['Saved JSON']=photos['View Items Loaned'];photos['SurfKraken on GitHub']=logo_b64();photos['Back']=photos['Return an Item']
def menu(items,prompt):
 vc='\r\n'.join(f'BEGIN:VCARD\r\nVERSION:3.0\r\nN:{n};;;;\r\nFN:{n}\r\nORG:{s}\r\nPHOTO;ENCODING=b;TYPE=JPEG:{photos[n]}\r\nEND:VCARD' for n,s in items)+'\r\n'
 v=text(vc);f=call('setitemname','Renamed Item',WFName='Loaner-menu.vcf',WFInput=att(v),WFDontIncludeFileExtension=False)
 c=call('detect.contacts','Contacts',WFInput=att(f));s=choice(c,prompt)
 return call('properties.contacts','Details of Contacts',WFContentItemPropertyName='Name',WFInput=att(s))
# First-run data creation and optional migration. Never write a new file if an existing one is present.
get=fileget();g=start_if(get,100)
d=dictionary(get);setvar('LoanData',d)
schema=value(var('LoanData'),'schema');bad=start_if(schema,5,'1')
alert('Loaner data needs attention','The saved file is not a supported Loaner JSON file. Nothing has been changed. Open Files and keep a backup before repairing it.');add('exit');end(bad)
otherwise(g)
d=dictionary(text('{"schema":"1"}'));setvar('LoanData',d)
# Original Loner note is only read during initialization and is never edited or deleted.
nd=copy.deepcopy(assets['legacy_note_filter'])
note=call('filter.notes','Note',**nd);m=start_if(note)
note_body=readtext(note)
legacy=match(note_body,r'(?m)^[\t \u00a0]*(?:[•·\-][\t \u00a0]*)?(?:\[RETURNED\][\t \u00a0]+)?[A-Za-z]{3,9}[\t \u00a0]+\d{1,2},[\t \u00a0]+\d{4}[\t \u00a0]*\|[^\r\n|]+\|[^\r\n]+')
mi=start_if(legacy)
rr=repeat(legacy)
clean=replace(var('Repeat Item'),r'^[\t \u00a0]*(?:[•·\-][\t \u00a0]*)?','',True)
ret=start_if(clean,8,'[RETURNED]');setvar('LegacyEntry',clean)
otherwise(ret);setvar('LegacyEntry',text('[OUT] \ufffc',clean));end(ret)
key=text('legacy_\ufffc',var('Repeat Index'));updated=setvalue(var('LoanData'),key,var('LegacyEntry'));setvar('LoanData',updated);endrepeat(rr)
cnt=count(legacy);alert('Loan history migrated','Imported \ufffc existing entries into Loaner.json. Your original note was left untouched.',cnt)
otherwise(mi);alert('Legacy note preserved','No loan lines could be read from your old note. Nothing in the note was changed. You can add the items to Loaner manually.');end(mi)
end(m)
save(var('LoanData'))
end(g)
# Startup-only GYAU-style update check. Parse only a valid build signature.
# User data is not passed into or touched by any update action.
# GitHub search returns an empty result list even before the first repository publication.
probe=call('url','URL',WFURLActionURL='https://api.github.com/search/repositories?q=Loaner+user%3Asurfkraken')
pr=call('downloadurl','Contents of URL',WFURL=one(probe),WFHTTPMethod='GET')
pt=readtext(pr);repo=match(pt,r'"full_name"\s*:\s*"surfkraken/Loaner"');exists=start_if(repo)
u=call('url','URL',WFURLActionURL=MANIFEST)
remote=call('downloadurl','Contents of URL',WFURL=one(u),WFHTTPMethod='GET')
raw=readtext(remote);sig=match(raw,r'"build"\s*:\s*\d+');valid=start_if(sig)
manifest=dictionary(raw);build=value(manifest,'build');new=start_if(build,2,str(BUILD))
link=value(manifest,'url');haslink=start_if(link,8,'https://www.icloud.com/shortcuts/')
notes=value(manifest,'release_notes')
alert('Loaner update available','Build \ufffc is ready.\n\n\ufffc\n\nTap OK to install. Your saved Loaner.json will not be changed.',build,notes)
openurl(link);add('exit');end(haslink);end(new);end(valid)
end(exists)
# Circular main menu.
loop=uid();add('repeat.count',WFRepeatCount=9999,WFControlFlowMode=0,GroupingIdentifier=loop)
sel=menu([('Loan an Item','Log it. Set the reminder.'),('View Items Loaned','See all your stuff'),('Return an Item','Got it back? Mark it.'),('Settings','Report, data file and SurfKraken'),('Quit','Close Loaner')],'Loaner\nTrack your shit')
# Loan action: save first, then create a reminder. Data stays independent of release.
g=start_if(sel,4,'Loan an Item')
item=call('ask','Provided Input',WFInputType='Text',WFAskActionPrompt='What did you loan?')
today=call('date','Date')
date=call('ask','Provided Input',WFInputType='Date',WFAskActionPrompt='On what date?',WFAskActionDefaultAnswerDate=one(today))
person=call('ask','Provided Input',WFInputType='Text',WFAskActionPrompt='Who did you loan it to?')
fd=fmt(date,'MMM d, yyyy')
newrow=text('[OUT] \ufffc | \ufffc | \ufffc',fd,person,item)
now=call('date','Date');stamp=fmt(now,'yyyyMMddHHmmssSSS');key=text('loan_\ufffc',stamp)
updated=setvalue(var('LoanData'),key,newrow);setvar('LoanData',updated);save(var('LoanData'))
adjust=call('adjustdate','Adjusted Date',WFDate=one(date),WFDuration={'Value':{'Unit':'days','Magnitude':'14.0'},'WFSerializationType':'WFQuantityFieldValue'})
due=call('format.date','Formatted Date',WFTimeFormatStyle='None',WFDate=one(adjust))
time=text('\ufffc 5:00 PM',due)
# Default Reminders list, no account-specific identifier from the template.
add('addnewreminder',UUID=uid(),WFCalendarItemCalendar='Reminders',WFAlertEnabled='Alert',WFCalendarItemTitle=tok('Loaner: Get \ufffc back from \ufffc (loaned \ufffc)',item,person,fd),WFAlertCustomTime=one(time))
alert('Loan recorded','\ufffc\nLoaned to: \ufffc\nDate: \ufffc\n\nReturn reminder: \ufffc at 5:00 PM.',item,person,fd,due)
end(g)
# Groups are derived from saved JSON, not Notes or a second database.
def groups():
 vals=value(var('LoanData'),which='All Values');joined=combine(vals)
 active=match(joined,r'(?m)^\[OUT\] [^\r\n]+');returned=match(joined,r'(?m)^\[RETURNED\] [^\r\n]+')
 return active,returned
def html_rows(matches,empty):
 cond=start_if(matches);v=combine(matches)
 v=replace(v,'&','&amp;');v=replace(v,'<','&lt;');v=replace(v,'>','&gt;')
 v=replace(v,r'(?m)^\[(?:OUT|RETURNED)\] ','',True)
 v=replace(v,r'\r?\n','</li><li>',True)
 setvar('HTMLRows',text('<ul style="margin:0;padding-left:23px;line-height:1.65"><li>\ufffc</li></ul>',v))
 otherwise(cond);setvar('HTMLRows',text('<p style="color:#8491a3;font-style:italic">'+empty+'</p>'));end(cond)
 # Snapshot before the other group overwrites the temporary variable.
 return text('\ufffc',var('HTMLRows'))
def report():
 active,returned=groups();ac=count(active);rc=count(returned)
 ar=html_rows(active,'Nothing currently out.');rr=html_rows(returned,'No returned items yet.')
 h=text('''<!DOCTYPE html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><body style="font-family:-apple-system,BlinkMacSystemFont,Arial;font-size:17px;color:#182232;background:#f2f5f8;margin:16px"><div style="background:#111b2c;color:#fff;border-radius:20px;padding:23px"><img width="74" height="74" style="border-radius:16px;float:right" src="data:image/jpeg;base64,'''+logo_b64()+'''"><div style="font-size:30px;font-weight:800;color:#a4ef36">LOANER</div><div style="font-size:15px;color:#d5dfeb">Track your shit</div><p style="font-size:13px;color:#aebacb">PERSONAL LOAN REPORT</p></div><table width="100%" cellspacing="10"><tr><td style="background:#fff1d8;border-radius:15px;padding:16px;color:#8e4b07"><b style="font-size:33px">\ufffc</b><br>STILL OUT</td><td style="background:#daf7e7;border-radius:15px;padding:16px;color:#136944"><b style="font-size:33px">\ufffc</b><br>RETURNED</td></tr></table><div style="padding:15px;background:#fff;border-radius:14px"><h2 style="color:#b56b11;font-size:21px">STILL OUT</h2>\ufffc</div><br><div style="padding:15px;background:#fff;border-radius:14px"><h2 style="color:#13834f;font-size:21px">RETURNED</h2>\ufffc</div><p style="text-align:center;color:#69768c;font-size:13px">🐙SurfKraken · Your data stays in Files</p></body></html>''',ac,rc,ar,rr)
 rich=call('getrichtextfromhtml','Rich Text from HTML',WFInput=att(h));add('previewdocument',WFInput=att(rich))
# View report, stay inside Shortcuts.
g=start_if(sel,4,'View Items Loaned');report();end(g)
# Return: select one active string, find its unique storage key, update in-place (not the note).
g=start_if(sel,4,'Return an Item');active,_=groups();have=start_if(active)
chosen=choice(active,'Which item came back?');returned=replace(chosen,r'^\[OUT\] ','[RETURNED] ',True)
keylist=value(var('LoanData'),which='All Keys');setvar('DidReturn',text('0'))
rr=repeat(keylist);pending=start_if(var('DidReturn'),4,'0')
current=value(var('LoanData'),var('Repeat Item'))
same=start_if(current,4,chosen)
updated=setvalue(var('LoanData'),var('Repeat Item'),returned);setvar('LoanData',updated);setvar('DidReturn',text('1'))
end(same);end(pending);endrepeat(rr)
done=start_if(var('DidReturn'),4,'1');save(var('LoanData'));alert('Returned','\ufffc\n\nSaved to Loaner.json.',returned)
otherwise(done);alert('Item not changed','The selected loan could not be located. Your saved data is unchanged.');end(done)
otherwise(have);alert('Nothing out','All recorded loans have been returned.');end(have);end(g)
# Settings submenu. Links and report; no manual update item.
g=start_if(sel,4,'Settings')
st=menu([('Report','Still out and returned'),('Saved JSON','View or share your saved data'),('SurfKraken on GitHub','Explore more shortcuts'),('Back','Main menu')],'Loaner | Settings')
sg=start_if(st,4,'Report');report();end(sg)
sg=start_if(st,4,'Saved JSON');f=fileget();add('previewdocument',WFInput=att(f));end(sg)
sg=start_if(st,4,'SurfKraken on GitHub');openurl('https://github.com/surfkraken');add('exit');end(sg)
end(g)
g=start_if(sel,4,'Quit');add('exit');end(g)
add('repeat.count',WFControlFlowMode=2,GroupingIdentifier=loop,UUID=uid())
# Structural verification, including token offset and branch integrity.
seen=set();stack=[]
def check(v):
 if isinstance(v,dict):
  if v.get('Type')=='ActionOutput':assert v['OutputUUID'] in seen,v
  if v.get('WFSerializationType')=='WFTextTokenString':
   x=v['Value'];expected={f'{{{len(x["string"][:i].encode("utf-16-le"))//2}, 1}}' for i,c in enumerate(x['string']) if c=='\ufffc'}
   assert expected==set(x['attachmentsByRange']),x
  for x in v.values():check(x)
 elif isinstance(v,list):
  for x in v:check(x)
for a in out:
 d=a['WFWorkflowActionParameters'];check(d)
 if 'UUID'in d:assert d['UUID'] not in seen;seen.add(d['UUID'])
 if 'WFControlFlowMode'in d:
  m=d['WFControlFlowMode'];q=d['GroupingIdentifier']
  if m==0:stack.append(q)
  else:
   assert q==stack[-1],(q,stack[-1])
   if m==2:stack.pop()
assert not stack
p={k:copy.deepcopy(v) for k,v in template.items() if k!='WFWorkflowActions'}
p['WFWorkflowName']='Loaner';p['WFWorkflowIcon']={'WFWorkflowIconStartColor':-2873601,'WFWorkflowIconGlyphNumber':59511};p['WFWorkflowActions']=out
b=plistlib.dumps(p,fmt=plistlib.FMT_BINARY,sort_keys=False);assert plistlib.loads(b)==p
(ROOT/'Loaner.shortcut').write_bytes(b)
print(len(out),'actions;',len(b),'bytes; all variable references, tokens and flow groups validated')
