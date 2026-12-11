"""Generate a native PBIP using the same PBIR / model.bim structure as Module 5.
Native rendering and DAX refresh must be checked in Power BI Desktop on Windows.
"""
from pathlib import Path, PureWindowsPath
import json,uuid,copy,math,sys
import pipeline
ROOT=Path(__file__).resolve().parent
NAME='FIN360_Module6_Transaction_Advisory'
def build(root=ROOT,target=None,windows_root=None):
    root=Path(root);target=Path(target or root/'powerbi/native_project');templates=root/'powerbi/templates';tables=pipeline.calculate(root)
    def load(n):return json.loads((templates/n).read_text(encoding='utf-8'))
    def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf-8')
    def uid(key):return uuid.uuid5(uuid.NAMESPACE_URL,'fin360-m6/'+key).hex[:20]
    def tag(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'fin360-m6/'+key))
    def fmt(k):
        return '0.00%' if k.endswith('_margin') or k.endswith('accretion') or k in {'stake','stake_after','irr','dilution','growth'} else '#,##0.00;(#,##0.00);-'
    model=load('model.json');model['name']=NAME;model['model']['tables']=[];byname={}
    for name,rows in tables.items():
        keys=list(rows[0]);cols=[];mtypes=[];quoted=[];numeric=[]
        for k in keys:
            values=[r[k] for r in rows if r[k] is not None];numeric_col=bool(values) and all(isinstance(v,(int,float)) for v in values) or k in {'irr','moic','ev_ebitda','value'}
            dtype='double' if numeric_col else 'string';typ='type number' if numeric_col else 'type text'
            if k in {'month','decision_date'} and not numeric_col:dtype='dateTime';typ='type date'
            cc=dict(name=k,dataType=dtype,sourceColumn=k,summarizeBy='none',lineageTag=tag(name+'/'+k))
            if dtype=='double':cc['formatString']=fmt(k)
            if dtype=='dateTime':cc['formatString']='yyyy-MM-dd'
            cols.append(cc);mtypes.append('{"'+k+'", '+typ+'}');quoted.append('"'+k+'"');
            if dtype!='string':numeric.append('"'+k+'"')
        path=str(PureWindowsPath(windows_root)/'output'/(name+'.csv')) if windows_root else str((root/'output'/(name+'.csv')).resolve())
        path=path.replace('"','""')
        expr=['let',f'    Source = Csv.Document(File.Contents("{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),','    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),','    Nulls = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, {'+', '.join(numeric)+'}),','    Typed = Table.TransformColumnTypes(Nulls, {'+', '.join(mtypes)+'}, "en-US"),','    Selected = Table.SelectColumns(Typed, {'+', '.join(quoted)+'})','in','    Selected']
        td=dict(name=name,lineageTag=tag(name),columns=cols,measures=[],partitions=[dict(name=name,mode='import',source=dict(type='m',expression=expr))]);model['model']['tables'].append(td);byname[name]=td
    def measure(t,n,e,fs):
        n='M6 '+n
        if n not in [m['name'] for m in byname[t]['measures']]:byname[t]['measures'].append(dict(name=n,expression=e,formatString=fs,lineageTag=tag(t+'/'+n)))
        return (t,n,'Measure')
    model['model']['annotations'][0]['value']=json.dumps(list(tables))
    def metric(k,title,fs='#,##0.00'):
        return measure('summary',title,f'CALCULATE(MAX(\'summary\'[value]), \'summary\'[metric] = "{k}")',fs)
    def m(t,k,title=None):return measure(t,title or k.replace('_',' ').title(),f'SELECTEDVALUE(\'{t}\'[{k}])',fmt(k))
    def field(t,k):return (t,k,'Column')
    def project(q):
        t,k,kind=q;return dict(field={kind:dict(Expression=dict(SourceRef=dict(Entity=t)),Property=k)},queryRef=t+'.'+k,nativeQueryRef=k)
    rep=target/(NAME+'.Report');sem=target/(NAME+'.SemanticModel');pages=rep/'definition/pages';order=[];vis_count=0
    def page(num,title,cards,graphs,tab):
        nonlocal vis_count
        pid=uid('page'+str(num));order.append(pid);d=load('page.json');d.update(name=pid,displayName=f'{num:02} | {title}');write(pages/pid/'page.json',d)
        def add(kind,title,state,x,y,w,h,sort=None):
            nonlocal vis_count
            vis_count+=1;vid=uid('visual'+str(vis_count));v=load(kind+'.json');v['name']=vid;v['position']=dict(x=x,y=y,z=vis_count*1000,width=w,height=h,tabOrder=vis_count*1000);query={'queryState':{role:{'projections':[project(q) for q in fields]} for role,fields in state.items()}}
            if sort:query['sortDefinition']={'sort':[{'field':project(sort)['field'],'direction':'Ascending'}]}
            v['visual']['query']=query;v['visual']['visualContainerObjects']['title'][0]['properties']['text']['expr']['Literal']['Value']="'"+title.replace("'","''")+"'";write(pages/pid/'visuals'/vid/'visual.json',v)
        for i,(title,q) in enumerate(cards):
            w=1240/len(cards);add('card',title,{'Values':[q]},20+i*w,12,w-8,100)
        top=125 if cards else 12
        for i,(kind,title,category,ys) in enumerate(graphs):
            w=1240/len(graphs);add(kind,title,{'Category':[category],'Y':ys},20+i*w,top,w-12,325,category)
        start=top+340 if graphs else top
        for i,(title,t,keys) in enumerate(tab):
            w=1240/len(tab);add('tableEx',title,{'Values':[field(t,k) for k in keys]},20+i*w,start,w-12,700-start)
    chk=measure('validation','Checks',"COUNTROWS('validation')",'0');passed=measure('validation','Passed checks','CALCULATE(COUNTROWS(\'validation\'), \'validation\'[status] = "PASS")','0');failed=measure('validation','Failed checks','[M6 Checks] - [M6 Passed checks]','0')
    page(1,'Executive | historical earnings and cash',[('FY26 operating EBITDA | INR cr',metric('fy26_operating_ebitda','FY26 operating EBITDA')),('FY26 CFO | INR cr',metric('fy26_cfo','FY26 CFO'))],[('clusteredColumnChart','Revenue | INR cr',field('history','period'),[m('history','revenue','Target revenue')]),('clusteredColumnChart','Earnings and operating cash | INR cr',field('history','period'),[m('history','operating_ebitda','Operating EBITDA'),m('history','cfo','Operating cash flow')])],[('Audited NACL consolidated | FY25 comparative from FY26 filing','history',['period','revenue','operating_ebitda','pat','cfo','cash_after_capex'])])
    page(2,'Actual acquisition and PPA',[('Initial stake consideration | INR cr',m('deal','consideration','Initial consideration')),('Initial voting stake',m('deal','stake','Initial stake')),('Disclosed goodwill | INR cr',metric('goodwill','Goodwill'))],[],[('Disclosed SPA and historical net debt proxy','deal',['consideration','stake','implied_price','implied_full_equity','illustrative_ev','ev_sales','rights_investment','stake_after']),('PPA | NCI derived as residual','ppa',['consideration','nci_residual','net_assets','intangibles','goodwill'])])
    page(3,'Quality of earnings',[('Illustrative normalised EBITDA | INR cr',metric('normalised_ebitda','Normalised EBITDA'))],[('clusteredBarChart','QoE signed amounts | INR cr',field('qoe','step'),[m('qoe','amount','QoE amount')])],[('Historical adjustments versus hypothetical adjustments','qoe',['step','amount','classification'])])
    page(4,'Working capital and debt-like items',[('Hypothetical NWC true-up | INR cr',metric('nwc_trueup','NWC true-up'))],[('clusteredColumnChart','Historical NWC and net debt proxy | INR cr',field('history','period'),[m('history','nwc','NWC'),m('history','net_debt','Net debt')])],[('Two-point historical peg; hypothetical closing haircuts','nwc',['peg','reported_closing','receivable_haircut','inventory_haircut','eligible_closing','price_trueup'])])
    page(5,'Illustrative enterprise to equity valuation',[],[('clusteredColumnChart','Sensitivity | INR cr',field('valuations','multiple'),[m('valuations','enterprise_value','Scenario EV'),m('valuations','equity_value','Scenario equity')])],[('Hypothetical 100% valuation on FY26, not the actual deal','valuations',['multiple','normalised_ebitda','enterprise_value','net_debt','debt_like','nwc_trueup','equity_value'])])
    page(6,'Illustrative M&A financing and EPS',[],[('clusteredColumnChart','EPS by synergy scenario | INR per share',field('ma','scenario'),[m('ma','base_eps','Buyer EPS'),m('ma','recurring_eps','Recurring EPS'),m('ma','first_year_eps','First year EPS')])],[('Synthetic buyer | not actual Coromandel financing','ma',['scenario','cash','debt','stock','recurring_accretion','first_year_accretion'])])
    page(7,'Advance Agrolife IPO',[('Offer-price post equity | INR cr',metric('ipo_post_equity','IPO post equity')),('New share dilution',metric('ipo_dilution','IPO dilution','0.00%'))],[('clusteredColumnChart','Illustrative static earnings price sensitivity',field('ipo_sensitivity','pe_multiple'),[m('ipo_sensitivity','implied_price','IPO scenario price')])],[('Final prospectus terms | INR cr except shares and price','ipo',['pre_shares','fresh_shares','post_shares','offer_price','gross_proceeds','expenses','net_proceeds','pre_pe','post_static_pe'])])
    page(8,'Independent synthetic LBO',[('Five-year illustrative IRR',metric('lbo_irr','LBO IRR','0.00%')),('Equity MOIC',metric('lbo_moic','LBO MOIC','0.00"x"'))],[('clusteredColumnChart','Cash sweep and remaining debt | INR cr',field('lbo_path','year'),[m('lbo_path','closing_debt','LBO debt'),m('lbo_path','repayment','LBO repayment')]),('clusteredColumnChart','Return sensitivity',field('lbo_sensitivity','scenario'),[m('lbo_sensitivity','irr','LBO sensitivity IRR')])],[('Debt schedule | INR cr','lbo_path',['year','ebitda','interest','tax','fcf','repayment','closing_debt','closing_cash','shortfall'])])
    page(9,'Due diligence requests and unresolved evidence',[],[],[('Public-source screening only; request private records','diligence',['area','observation','request','status'])])
    page(10,'Controls and provenance',[('Checks',chk),('Passed',passed),('Failed',failed)],[],[('Financial validation','validation',['check_name','status','detail']),('Source register','sources',['source_id','scope','url'])])
    d=load('project.json');d['artifacts'][0]['report']['path']=NAME+'.Report';write(target/(NAME+'.pbip'),d)
    d=load('definition.pbir');d['datasetReference']['byPath']['path']='../'+NAME+'.SemanticModel';write(rep/'definition.pbir',d)
    write(rep/'definition/report.json',load('report.json'));write(rep/'definition/version.json',load('version.json'));d=load('pages.json');d.update(pageOrder=order,activePageName=order[0]);write(pages/'pages.json',d);write(sem/'definition.pbism',load('definition.pbism'));write(sem/'model.bim',model)
    # Case-insensitive namespace test: protect against the Module 5 column/measure collision.
    colnames={c['name'].casefold() for t in byname.values() for c in t['columns']}
    measures=[m['name'].casefold() for t in byname.values() for m in t['measures']]
    assert len(measures)==len(set(measures)), 'Duplicate measure names'
    assert not colnames.intersection(measures), 'Column/measure collision'
    # field and position structural verification
    for path in pages.glob('*/visuals/*/visual.json'):
        v=json.loads(path.read_text());pos=v['position'];assert pos['x']+pos['width']<=1280 and pos['y']+pos['height']<=720
        for role in v['visual']['query']['queryState'].values():
            for pr in role['projections']:
                kind,obj=next(iter(pr['field'].items()));t=obj['Expression']['SourceRef']['Entity'];assert obj['Property'] in [a['name'] for a in byname[t]['measures' if kind=='Measure' else 'columns']]
    total=sum(len(t['measures']) for t in byname.values());print(f'PASS: PBIP structural checks | {len(order)} pages | {vis_count} visuals | {len(byname)} tables | {total} measures');return dict(pages=len(order),visuals=vis_count,tables=len(byname),measures=total)
if __name__=='__main__':build(windows_root=r'C:\FIN360_AI\FIN360_Module6_Final')
