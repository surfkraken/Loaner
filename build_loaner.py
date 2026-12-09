#!/usr/bin/env python3
"""Build the native, unsigned Loaner shortcut. No third-party actions."""
import plistlib,uuid,copy,pathlib,re,base64,io,json
from PIL import Image,ImageDraw
ROOT=pathlib.Path(__file__).resolve().parent
# The exported template supplies app/client metadata and a tested reminder schema.
assets=json.loads((ROOT/'build-assets.json').read_text())
template=assets['metadata']
BUILD=108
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
def typed(r,cls):
 r=copy.deepcopy(r)
 r.setdefault('Aggrandizements',[]).append({'Type':'WFCoercionVariableAggrandizement','CoercionItemClass':cls})
 return r
def start_if(r,code=100,value=None):
 # Materialize ambiguous dictionary and named variables to a native typed output.
 # Text output is recognized by the editor; the original variable may be Any.
 if code in (4,5,8):
  r=text('\ufffc',r)
  r=typed(r,'WFStringContentItem')
  if not isinstance(value,str):
   value=typed(text('\ufffc',value),'WFStringContentItem')
 elif code in (0,1,2,3):
  r=call('detect.number','Numbers',WFInput=att(r))
  r=typed(r,'WFNumberContentItem')
  if not isinstance(value,str):
   value=typed(call('detect.number','Numbers',WFInput=att(value)),'WFNumberContentItem')
 g=uid();d={'WFControlFlowMode':0,'GroupingIdentifier':g,'WFInput':{'Type':'Variable','Variable':att(r)},'WFCondition':code}
 if value is not None:
  if code in (0,1,2,3):
   d['WFNumberValue']=int(value) if isinstance(value,str) else att(value)
  else:
   d['WFConditionalActionString']=value if isinstance(value,str) else one(value)
 add('conditional',**d);return g
def otherwise(g):add('conditional',WFControlFlowMode=1,GroupingIdentifier=g)
def end(g):add('conditional',WFControlFlowMode=2,GroupingIdentifier=g,UUID=uid())
# Use an explicit index and list item output instead of scope-sensitive Repeat Item.
def repeat(r,as_text=True):
 counter='LoopIndex'+str(len(out));setvar(counter,text('0'))
 g=uid();add('repeat.each',WFControlFlowMode=0,GroupingIdentifier=g,WFInput=att(r))
 i=call('math','Calculation Result',WFInput=att(typed(var(counter),'WFNumberContentItem')),WFMathOperation='+',WFMathOperand=1)
 setvar(counter,i)
 item=call('getitemfromlist','Item from List',WFInput=att(r),WFItemSpecifier='Item At Index',WFItemIndex=att(typed(i,'WFNumberContentItem')))
 return g,text('\ufffc',item) if as_text else item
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
def save(r,overwrite=True):
 # Convert dictionary to JSON text, explicitly name the file, then overwrite only on data commits.
 js=readtext(r)
 named=call('setitemname','Renamed Item',WFName=PATH,WFInput=att(js),WFDontIncludeFileExtension=False)
 return call('documentpicker.save','Saved File',WFInput=att(named),WFAskWhereToSave=False,WFFileDestinationPath=PATH,WFSaveFileOverwrite=overwrite,WFFileStorageService='iCloud Drive')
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
photos['Settings']=gear();photos['Saved JSON']=photos['View Items Loaned'];photos['SurfKraken on GitHub']=logo_b64();photos['Back']=photos['Return an Item'];photos['Report Preferences']=photos['Settings'];photos['Clear Returned History']=photos['Return an Item'];photos['Erase All Data']=photos['Quit']
def menu(items,prompt):
 vc='\r\n'.join(f'BEGIN:VCARD\r\nVERSION:3.0\r\nN:{n};;;;\r\nFN:{n}\r\nORG:{s}\r\nPHOTO;ENCODING=b;TYPE=JPEG:{photos[n]}\r\nEND:VCARD' for n,s in items)+'\r\n'
 v=text(vc);f=call('setitemname','Renamed Item',WFName='Loaner-menu.vcf',WFInput=att(v),WFDontIncludeFileExtension=False)
 c=call('detect.contacts','Contacts',WFInput=att(f));s=choice(c,prompt)
 return call('properties.contacts','Details of Contacts',WFContentItemPropertyName='Name',WFInput=att(s))
# Metadata is the first action; update check precedes all local data access.
add('comment',WFCommentActionText=f'Loaner\nVersion: 1.0\nBuild: {BUILD}\nBy 🐙SurfKraken\nhttps://github.com/surfkraken/Loaner')
# Read public manifest only. No loan file or user data enters the updater.
u=call('url','URL',WFURLActionURL=MANIFEST)
remote=call('downloadurl','Contents of URL',WFURL=one(u),WFHTTPMethod='GET')
raw=readtext(remote)
sig=match(raw,r'"build"\s*:\s*[0-9]+\s*(?=[,}])');valid=start_if(sig)
build=call('detect.number','Numbers',WFInput=att(sig));new=start_if(build,2,str(BUILD))
# Extract only a signed iCloud shortcut URL; blank or malformed URLs are ignored.
urlfield=match(raw,r'"url"\s*:\s*"https://www\.icloud\.com/shortcuts/[0-9a-fA-F]{32}"')
haslink=start_if(urlfield)
link=replace(urlfield,r'^"url"\s*:\s*"|"$','',True)
options=text('Install Update\nContinue with Current Version')
spl=call('text.split','Split Text',text=one(options),WFTextSeparator='New Lines')
prompt=text('Loaner build \ufffc is available. Your saved data stays untouched.',build)
pick=call('choosefromlist','Chosen Item',WFInput=att(spl),WFChooseFromListActionPrompt=one(prompt),WFChooseFromListActionSelectMultiple=False)
install=start_if(pick,4,'Install Update');openurl(link);add('exit');end(install)
end(haslink);end(new);end(valid)
# Only create a database if missing; initial save can never overwrite.
get=fileget();g=start_if(get,101)
fresh=dictionary(text('{"schema":"1","report_days":"90"}'))
save(fresh,overwrite=False)
end(g)
# Always reload the canonical file, including after first-run initialization.
get=fileget();present=start_if(get)
d=dictionary(get);setvar('LoanData',d)
schema=value(var('LoanData'),'schema');bad=start_if(schema,5,'1')
alert('Loaner data needs attention','The saved file is not a supported Loaner JSON file. Nothing has been changed. Open Files and keep a backup before repairing it.');add('exit');end(bad)
otherwise(present);alert('Loaner data unavailable','Could not open Loaner.json. No loan data has been changed.');add('exit');end(present)
# Persistent report preference, backward compatible.
vals=value(var('LoanData'),which='All Keys');keys=combine(vals)
prefkey=match(keys,r'(?m)^report_days$');g=start_if(prefkey)
pref=value(var('LoanData'),'report_days');setvar('ReportDays',pref)
otherwise(g);setvar('ReportDays',text('90'));end(g)
# Circular main and settings menus, using one navigation state.
setvar('MenuScreen',text('main'))
loop=uid();add('repeat.count',WFRepeatCount=9999,WFControlFlowMode=0,GroupingIdentifier=loop)
main_screen=start_if(var('MenuScreen'),4,'main')
sel=menu([('Loan an Item','Log it. Set the reminder.'),('View Items Loaned','See all your stuff'),('Return an Item','Got it back? Mark it.'),('Settings','Preferences, data and SurfKraken'),('Quit','Close Loaner')],'Loaner\nTrack your shit')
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
# Groups are derived from saved JSON, not a second database.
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
def namedrow(row,stamp):
 name=text('\ufffc.txt',stamp)
 return call('setitemname','Renamed Item',WFName=one(name),WFInput=att(row),WFDontIncludeFileExtension=False)
def appendrow(bucket,row,stamp):
 f=namedrow(row,stamp)
 add('appendvariable',WFVariableName=bucket,WFInput=att(f))
def sortedrows(bucket,order,pattern):
 # All files here are transient objects, not filesystem writes.
 inp=att(var(bucket))
 sortedfiles=call('filter.files','Files',WFContentItemInputParameter=inp,WFContentItemSortProperty='Name',WFContentItemSortOrder=order,WFContentItemLimitEnabled=False)
 setvar('SortedLines',text(''))
 g,rawitem=repeat(sortedfiles,False)
 body=readtext(rawitem)
 setvar('SortedLines',text('\ufffc\n\ufffc',var('SortedLines'),body))
 endrepeat(g)
 return match(var('SortedLines'),pattern)
def report():
 active,returned=groups();ac=count(active);rc=count(returned)
 sentinel=text('Loaner report marker')
 setvar('OutFiles',namedrow(sentinel,text('99999999')))
 setvar('ReturnFiles',namedrow(sentinel,text('00000000')))
 # Sort outstanding by the actual date typed when lending, not storage order.
 have=start_if(active);r,row=repeat(active)
 loantext=replace(row,r'^\[OUT\] ([^|]+) \|.*$','$1',True)
 loan=call('detect.date','Dates',WFInput=att(loantext))
 good=start_if(loan);appendrow('OutFiles',row,fmt(loan,'yyyyMMdd'))
 otherwise(good);appendrow('OutFiles',row,text('99999998'));end(good)
 endrepeat(r);end(have)
 # Return date is stored separately; leave original loan date intact.
 shown=start_if(var('ReportDays'),5,'0')
 setvar('Cutoff',text('0'))
 now=call('date','Date')
 for days in (30,90,365):
  g=start_if(var('ReportDays'),4,str(days))
  dt=call('adjustdate','Adjusted Date',WFDate=one(now),WFAdjustOperation='Subtract',WFDuration={'Value':{'Unit':'days','Magnitude':str(days+1)},'WFSerializationType':'WFQuantityFieldValue'})
  setvar('Cutoff',fmt(dt,'yyyyMMdd'));end(g)
 keys=value(var('LoanData'),which='All Keys');keytext=combine(keys)
 dates=match(keytext,r'(?m)^returned_at_[^\r\n]+')
 have=start_if(dates);r,loopitem=repeat(dates)
 validkey=start_if(loopitem);stamp=value(var('LoanData'),loopitem)
 recent=start_if(stamp,2,var('Cutoff'))
 loan_key=replace(loopitem,'^returned_at_','',True)
 row=value(var('LoanData'),loan_key);valid=start_if(row,8,'[RETURNED]')
 displaystamp=replace(stamp,r'^(\d{4})(\d{2})(\d{2})$','$1-$2-$3',True)
 decorated=text('\ufffc | Returned: \ufffc',row,displaystamp)
 appendrow('ReturnFiles',decorated,stamp)
 end(valid);end(recent);end(validkey);endrepeat(r);end(have)
 # Legacy rows without a known actual return date appear only in All history.
 allhistory=start_if(var('ReportDays'),4,'all')
 loans=match(keytext,r'(?m)^(?:loan_|legacy_)[^\r\n]+')
 have=start_if(loans);r,key=repeat(loans)
 row=value(var('LoanData'),key);returnedrow=start_if(row,8,'[RETURNED]')
 returnkey=text('returned_at_\ufffc',key);pat=text('(?m)^\ufffc$',returnkey)
 # The key is a generated timestamp or legacy index, not arbitrary user text.
 found=call('text.match','Matches',text=one(keytext),WFMatchTextPattern=one(pat),WFMatchTextCaseSensitive=True)
 missing=start_if(found,101)
 appendrow('ReturnFiles',text('\ufffc | Return date unknown',row),text('00000001'))
 end(missing);end(returnedrow);endrepeat(r);end(have);end(allhistory);end(shown)
 sortedactive=sortedrows('OutFiles','A to Z',r'(?m)^\[OUT\] [^\r\n]+')
 sortedreturned=sortedrows('ReturnFiles','Z to A',r'(?m)^\[RETURNED\] [^\r\n]+')
 ar=html_rows(sortedactive,'Nothing currently out.');rr=html_rows(sortedreturned,'No returned items in this report window.')

 h=text('''<!DOCTYPE html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><body style="font-family:-apple-system,BlinkMacSystemFont,Arial;font-size:17px;color:#182232;background:#f2f5f8;margin:16px"><div style="background:#111b2c;color:#fff;border-radius:20px;padding:23px"><img width="74" height="74" style="border-radius:16px;float:right" src="data:image/jpeg;base64,'''+logo_b64()+'''"><div style="font-size:30px;font-weight:800;color:#a4ef36">LOANER</div><div style="font-size:15px;color:#d5dfeb">Track your shit</div><p style="font-size:13px;color:#aebacb">PERSONAL LOAN REPORT</p></div><table width="100%" cellspacing="10"><tr><td style="background:#fff1d8;border-radius:15px;padding:16px;color:#8e4b07"><b style="font-size:33px">\ufffc</b><br>STILL OUT</td><td style="background:#daf7e7;border-radius:15px;padding:16px;color:#136944"><b style="font-size:33px">\ufffc</b><br>TOTAL RETURNED</td></tr></table><div style="padding:15px;background:#fff;border-radius:14px"><h2 style="color:#b56b11;font-size:21px">STILL OUT</h2><p style="color:#69768c;font-size:13px">Oldest loan first</p>\ufffc</div><br><div style="padding:15px;background:#fff;border-radius:14px"><h2 style="color:#13834f;font-size:21px">RETURNED</h2><p style="color:#69768c;font-size:13px">Latest return first · Original loan date shown first</p>\ufffc</div><p style="text-align:center;color:#69768c;font-size:13px">🐙SurfKraken · Your data stays in Files</p></body></html>''',ac,rc,ar,rr)
 rich=call('getrichtextfromhtml','Rich Text from HTML',WFHTML=one(h));add('previewdocument',WFInput=att(rich))
# View report, stay inside Shortcuts.
g=start_if(sel,4,'View Items Loaned');report();end(g)
# Return: select one active string, find its unique storage key, update in-place.
g=start_if(sel,4,'Return an Item');active,_=groups();have=start_if(active)
chosen=choice(active,'Which item came back?');returned=replace(chosen,r'^\[OUT\] ','[RETURNED] ',True)
keylist=value(var('LoanData'),which='All Keys');setvar('DidReturn',text('0'))
rr,loopitem=repeat(keylist);pending=start_if(var('DidReturn'),4,'0')
validkey=start_if(loopitem);current=value(var('LoanData'),loopitem)
same=start_if(current,4,chosen)
updated=setvalue(var('LoanData'),loopitem,returned);setvar('LoanData',updated)
returnkey=text('returned_at_\ufffc',loopitem);today=call('date','Date');returnstamp=fmt(today,'yyyyMMdd')
updated=setvalue(var('LoanData'),returnkey,returnstamp);setvar('LoanData',updated);setvar('DidReturn',text('1'))
end(same);end(validkey);end(pending);endrepeat(rr)
done=start_if(var('DidReturn'),4,'1');save(var('LoanData'));alert('Returned','\ufffc\n\nSaved to Loaner.json.',returned)
otherwise(done);alert('Item not changed','The selected loan could not be located. Your saved data is unchanged.');end(done)
otherwise(have);alert('Nothing out','All recorded loans have been returned.');end(have);end(g)
# Settings submenu. Links and report; no manual update item.
g=start_if(sel,4,'Settings');setvar('MenuScreen',text('settings'));end(g)
g=start_if(sel,4,'Quit');add('exit');end(g)
end(main_screen)
g=start_if(var('MenuScreen'),4,'settings')
st=menu([('Report Preferences','Choose how much history to show'),('Clear Returned History','Remove completed loans only'),('Saved JSON','View or share your saved data'),('Erase All Data','Reset your entire loan history'),('SurfKraken on GitHub','Explore more shortcuts'),('Back','Main menu')],'Loaner | Settings')
sg=start_if(st,4,'Report Preferences')
options=text('Outstanding items only\nLast 30 days\nLast 90 days\nLast year\nAll returned items')
spl=call('text.split','Split Text',text=one(options),WFTextSeparator='New Lines')
pick=choice(spl,'Returned history to display')
for label,days in [('Outstanding items only','0'),('Last 30 days','30'),('Last 90 days','90'),('Last year','365'),('All returned items','all')]:
 pg=start_if(pick,4,label);setvar('ReportDays',text(days));updated=setvalue(var('LoanData'),'report_days',var('ReportDays'));setvar('LoanData',updated);save(var('LoanData'));alert('Report preference saved',label);end(pg)
end(sg)
sg=start_if(st,4,'Clear Returned History')
confirm=call('ask','Provided Input',WFInputType='Text',WFAskActionPrompt='Permanently delete returned history only? Outstanding loans stay. Type CLEAR exactly (case-sensitive, all capitals) to confirm.')
exact=match(confirm,r'\ACLEAR\z');ok=start_if(exact)
original_active,_=groups();original_count=count(original_active)
fresh=dictionary(text('{"schema":"1"}'));setvar('CleanData',fresh)
updated=setvalue(var('CleanData'),'report_days',var('ReportDays'));setvar('CleanData',updated)
keys=value(var('LoanData'),which='All Keys');r,loopitem=repeat(keys)
validkey=start_if(loopitem);row=value(var('LoanData'),loopitem);active=start_if(row,8,'[OUT]')
updated=setvalue(var('CleanData'),loopitem,row);setvar('CleanData',updated);end(active);end(validkey);endrepeat(r)
cleanvals=value(var('CleanData'),which='All Values');cleanlines=combine(cleanvals)
cleanactive=match(cleanlines,r'(?m)^\[OUT\] [^\r\n]+');cleancount=count(cleanactive)
verified=start_if(cleancount,4,original_count)
setvar('LoanData',var('CleanData'));save(var('LoanData'));alert('History cleared','Returned loans deleted. Outstanding loans are unchanged.')
otherwise(verified);alert('History not cleared','Outstanding loan verification failed. Your saved file was not changed.');end(verified)
otherwise(ok);alert('Operation not completed','Incorrect confirmation. Type CLEAR exactly in capital letters. No data was deleted.');end(ok);end(sg)
sg=start_if(st,4,'Erase All Data')
confirm=call('ask','Provided Input',WFInputType='Text',WFAskActionPrompt='Permanently erase every loan and reset report preferences? Existing Apple Reminders are not deleted. Type ERASE exactly (case-sensitive, all capitals) to confirm.')
exact=match(confirm,r'\AERASE\z');ok=start_if(exact)
setvar('LoanData',dictionary(text('{"schema":"1","report_days":"90"}')));setvar('ReportDays',text('90'));save(var('LoanData'));alert('Loaner reset','All loan history erased.')
otherwise(ok);alert('Operation not completed','Incorrect confirmation. Type ERASE exactly in capital letters. No data was deleted.');end(ok);end(sg)
sg=start_if(st,4,'Saved JSON');f=fileget();add('previewdocument',WFInput=att(f));end(sg)
sg=start_if(st,4,'SurfKraken on GitHub');openurl('https://github.com/surfkraken');add('waittoreturn');end(sg)
sg=start_if(st,4,'Back');setvar('MenuScreen',text('main'));end(sg)
end(g)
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
