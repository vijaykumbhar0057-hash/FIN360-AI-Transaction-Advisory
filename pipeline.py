"""FIN360 M6: transaction advisory. Standard library; all money in INR crore unless named otherwise."""
from pathlib import Path
from contextlib import closing
import csv,json,sqlite3,math,html,statistics
ROOT=Path(__file__).resolve().parent

def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def inputs(root):
    root=Path(root);h=read_csv(root/'data/history.csv')
    h=[{k:(v if k in ('period','source_id') else float(v)) for k,v in r.items()} for r in h]
    return h,json.loads((root/'data/deal.json').read_text()),json.loads((root/'data/assumptions.json').read_text()),read_csv(root/'data/sources.csv')
def close(a,b,tol=1e-8):return math.isclose(a,b,abs_tol=tol,rel_tol=1e-9)
def lbo(a,growth=None,exit_multiple=None):
    growth=a['lbo_growth'] if growth is None else growth;exit_multiple=a['lbo_exit_multiple'] if exit_multiple is None else exit_multiple
    ev=a['lbo_ebitda']*a['entry_multiple'];debt=ev*a['lbo_debt_fraction'];eq=ev+a['lbo_fee']-debt;cash=0;ebitda=a['lbo_ebitda'];rows=[]
    for y in range(1,int(a['lbo_years'])+1):
        old=debt;opening_cash=cash;prev=ebitda;ebitda*=1+growth;da=ebitda*a['lbo_da_ratio'];interest=old*a['lbo_rate'];tax=max(0,ebitda-da-interest)*a['tax_rate'];capex=ebitda*a['lbo_capex_ratio'];wc=(ebitda-prev)*a['lbo_wc_ratio'];fcf=ebitda-interest-tax-capex-wc
        available=opening_cash+fcf;repay=min(old,max(0,available));cash=max(0,available-repay);shortfall=max(0,-available);debt=old-repay
        rows.append(dict(year=y,ebitda=ebitda,opening_debt=old,interest=interest,tax=tax,da=da,capex=capex,delta_wc=wc,fcf=fcf,repayment=repay,closing_debt=debt,opening_cash=opening_cash,closing_cash=cash,shortfall=shortfall))
    exit_ev=ebitda*exit_multiple;exit_equity=max(0,exit_ev-debt+cash);moic=exit_equity/eq;valid=all(r['shortfall']<=1e-9 for r in rows)
    return rows,dict(entry_ev=ev,entry_debt=ev*a['lbo_debt_fraction'],entry_equity=eq,fee=a['lbo_fee'],exit_ev=exit_ev,exit_debt=debt,exit_cash=cash,exit_equity=exit_equity,moic=moic if valid else None,irr=moic**(1/int(a['lbo_years']))-1 if valid else None,status='FUNDED' if valid else 'UNFUNDED')
def calculate(root=ROOT):
    h,d,a,s=inputs(root);checks=[]
    def ck(name,ok,detail=''):
        checks.append(dict(check_name=name,status='PASS' if ok else 'FAIL',detail=detail))
        if not ok:raise ValueError(name+': '+detail)
    ck('Exact historical periods',[r['period'] for r in h]==['FY25','FY26']);ck('Unique sources',len({r['source_id'] for r in s})==len(s));ck('Source links',all(r['url'].startswith('https://') for r in s));ck('Finite inputs',all(math.isfinite(v) for v in list(d.values())+list(a.values())+[v for r in h for v in r.values() if isinstance(v,(float,int))]));
    ck('Fractions valid',all(0<=a[k]<=1 for k in ['cash_fraction','cash_funded_fraction','tax_rate','lbo_debt_fraction','target_stake']) and 0<d['stake']<=1 and d['stake']<d['stake_after_rights']<=1);ck('Positive denominators',all(a[k]>0 for k in ['buyer_pat','buyer_shares_cr','buyer_share_price','lbo_ebitda','entry_multiple','lbo_exit_multiple','deal_equity_price']) and a['lbo_years']==int(a['lbo_years']) and 1<=a['lbo_years']<=20);ck('Nonnegative model costs',all(a[k]>=0 for k in ['qoe_addback','qoe_recurring_cost','receivable_haircut','inventory_haircut','debt_like','debt_rate','cash_yield','integration_cost','ppa_amort','transaction_fee','lbo_fee','lbo_rate','lbo_da_ratio','lbo_capex_ratio','lbo_wc_ratio']) and a['lbo_growth']>-1)
    history=[]
    for r in h:
        p=r['period'];ck(p+' source',r['source_id'] in {v['source_id'] for v in s});ck(p+' positive inputs',r['revenue']>0 and all(r[k]>=0 for k in ['finance_cost','da','capex','inventory','receivables','payables','current_borrowings','noncurrent_borrowings','cash','assets','lease_current','lease_noncurrent']));ck(p+' PBT bridge',close(r['pbt_pre_exception_pre_associate']+r['exceptional']+r['associate'],r['pbt']));ck(p+' PAT bridge',close(r['pbt']-r['tax'],r['pat']));ck(p+' balance identity',close(r['assets'],r['equity']+r['liabilities']))
        headline=r['pbt']+r['finance_cost']+r['da'];pre=headline-r['exceptional']-r['associate'];op=pre-r['other_income'];debt=r['current_borrowings']+r['noncurrent_borrowings']+r['lease_current']+r['lease_noncurrent'];nwc=r['inventory']+r['receivables']-r['payables']
        ck(p+' EBITDA alternate',close(pre,r['pbt_pre_exception_pre_associate']+r['finance_cost']+r['da']))
        history.append(dict(**r,headline_ebitda=headline,pre_exception_ebitda=pre,operating_ebitda=op,operating_margin=op/r['revenue'],nwc=nwc,gross_debt=debt,net_debt=debt-r['cash'],cash_after_capex=r['cfo']-r['capex']))
    old,new=history
    qoe=[dict(step='Reported PBT plus finance and D&A',amount=new['headline_ebitda'],classification='DERIVED'),dict(step='Remove exceptional item',amount=-new['exceptional'],classification='DISCLOSED'),dict(step='Remove associate result',amount=-new['associate'],classification='DISCLOSED'),dict(step='Remove other income',amount=-new['other_income'],classification='DISCLOSED'),dict(step='Hypothetical nonrecurring addback',amount=a['qoe_addback'],classification='ILLUSTRATIVE'),dict(step='Hypothetical recurring cost omitted',amount=-a['qoe_recurring_cost'],classification='ILLUSTRATIVE')];norm=sum(r['amount'] for r in qoe);ck('QoE bridge',close(norm,new['operating_ebitda']+a['qoe_addback']-a['qoe_recurring_cost']))
    ck('Haircuts within balances',a['inventory_haircut']<=new['inventory'] and a['receivable_haircut']<=new['receivables']);peg=(old['nwc']+new['nwc'])/2;adjusted=new['nwc']-a['receivable_haircut']-a['inventory_haircut'];trueup=adjusted-peg
    nwc=[dict(peg=peg,reported_closing=new['nwc'],receivable_haircut=a['receivable_haircut'],inventory_haircut=a['inventory_haircut'],eligible_closing=adjusted,price_trueup=trueup,scope='Hypothetical FY26 close; two year-end observations, not negotiated peg')];ck('NWC true-up',close(trueup+peg+ a['receivable_haircut']+a['inventory_haircut'],new['nwc']))
    eq=d['consideration']/d['stake'];ev=eq+old['net_debt'];deal=[dict(consideration=d['consideration'],stake=d['stake'],shares_acquired=d['shares_acquired'],implied_price=d['consideration']*1e7/d['shares_acquired'],implied_full_equity=eq,fy25_net_debt_proxy=old['net_debt'],illustrative_ev=ev,ev_sales=ev/old['revenue'],ev_ebitda=None,rights_investment=d['rights_investment'],stake_after=d['stake_after_rights'])];ck('Implied equity',close(eq*d['stake'],d['consideration']));ck('Loss-making EBITDA multiple suppressed',old['operating_ebitda']<0);ck('Announced price approximate',abs(deal[0]['implied_price']-d['announced_price'])<.1)
    nci=d['goodwill']+d['net_assets']+d['intangibles']-d['consideration'];ppa=[dict(consideration=d['consideration'],nci_residual=nci,net_assets=d['net_assets'],intangibles=d['intangibles'],goodwill=d['goodwill'])];ck('PPA bridge',close(d['consideration']+nci-d['net_assets']-d['intangibles'],d['goodwill']));ck('PPA implied NCI nonnegative',nci>=0)
    # Separate 100% EV price negotiation case using FY26 earnings and balances, not the actual SPA.
    valuations=[]
    for mult in [6,8,10,12]:
        model_ev=norm*mult;net=new['net_debt']+a['debt_like'];equity=model_ev-net+trueup
        valuations.append(dict(multiple=mult,normalised_ebitda=norm,enterprise_value=model_ev,net_debt=new['net_debt'],debt_like=a['debt_like'],nwc_trueup=trueup,equity_value=equity));ck(f'EV bridge {mult}x',close(equity+net-trueup,model_ev))
    # buyer independent synthetic, funding of stake only; target PAT proxy is post-tax, synergies/ppa/interest pre-tax.
    ma=[];price=a['deal_equity_price'];cash_total=price*a['cash_fraction'];debt=cash_total*(1-a['cash_funded_fraction']);cash=cash_total-debt;stock=price-cash_total;newshares=stock/a['buyer_share_price'];base_eps=a['buyer_pat']/a['buyer_shares_cr'];ck('M&A sources balance',close(cash+debt+stock,price))
    for label,synergy in [('No synergy',0),('Base',a['synergy']),('High synergy',a['synergy']*1.5)]:
        # target-level synergy/amortisation allocated to stake; buyer-level financing and integration expense wholly attributed.
        recurring=a['buyer_pat']+a['target_stake']*(a['target_pat']+(synergy-a['ppa_amort'])*(1-a['tax_rate']))-(debt*a['debt_rate']+cash*a['cash_yield'])*(1-a['tax_rate']);first=recurring-(a['integration_cost']+a['transaction_fee'])*(1-a['tax_rate']);shares=a['buyer_shares_cr']+newshares
        ma.append(dict(scenario=label,price=price,cash=cash,debt=debt,stock=stock,synergy=synergy,base_eps=base_eps,shares_after_cr=shares,recurring_pat=recurring,recurring_eps=recurring/shares,first_year_eps=first/shares,recurring_accretion=recurring/shares/base_eps-1,first_year_accretion=first/shares/base_eps-1));ck('M&A EPS '+label,close(ma[-1]['first_year_eps']*shares,first))
    ck('IPO share inputs',d['ipo_pre_shares']>0 and d['ipo_new_shares']>0 and 0<=d['ipo_employee_shares']<=d['ipo_new_shares'] and 0<=d['ipo_employee_discount']<d['ipo_price'] and d['ipo_pat']>0);post=d['ipo_pre_shares']+d['ipo_new_shares'];gross=(d['ipo_new_shares']*d['ipo_price']-d['ipo_employee_shares']*d['ipo_employee_discount'])/1e7;ck('IPO gross rounding',close(gross,d['ipo_gross'],.001));ck('IPO proceeds bridge',close(d['ipo_gross']-d['ipo_expenses'],d['ipo_net']));ck('IPO uses bridge',close(d['ipo_wc']+d['ipo_gcp'],d['ipo_net']));ipo=[dict(pre_shares=d['ipo_pre_shares'],fresh_shares=d['ipo_new_shares'],post_shares=post,offer_price=d['ipo_price'],gross_proceeds=d['ipo_gross'],expenses=d['ipo_expenses'],net_proceeds=d['ipo_net'],working_capital_use=d['ipo_wc'],general_corporate_use=d['ipo_gcp'],post_equity_value=post*d['ipo_price']/1e7,dilution=d['ipo_new_shares']/post,pre_pe=d['ipo_price']/d['ipo_eps'],post_static_pe=post*d['ipo_price']/1e7/d['ipo_pat'],post_static_eps=d['ipo_pat']*1e7/post)];ck('IPO dilution valid',0<ipo[0]['dilution']<1)
    ipo_sensitivity=[dict(pe_multiple=m,static_eps=ipo[0]['post_static_eps'],implied_price=m*ipo[0]['post_static_eps']) for m in [15,20,25,30]]
    lpath,lsum=lbo(a);ck('LBO sources uses',close(lsum['entry_equity']+lsum['entry_debt'],lsum['entry_ev']+lsum['fee']));ck('LBO positive equity',lsum['entry_equity']>0)
    for r in lpath:
        ck('LBO debt bridge '+str(r['year']),close(r['opening_debt']-r['repayment'],r['closing_debt']) and r['closing_debt']>=0);ck('LBO cash bridge '+str(r['year']),close(r['opening_cash']+r['fcf']+r['shortfall']-r['repayment'],r['closing_cash']))
    ck('LBO exit bridge',close(lsum['exit_equity'],max(0,lsum['exit_ev']-lsum['exit_debt']+lsum['exit_cash'])))
    if lsum['status']=='FUNDED':ck('LBO IRR',close((1+lsum['irr'])**a['lbo_years'],lsum['moic']))
    sens=[]
    for g in [0,.04,.08,.12]:
        for m in [6,8,10]:
            _,z=lbo(a,g,m);sens.append(dict(growth=g,exit_multiple=m,scenario=f'{g:.0%} | {m}x',irr=z['irr'],moic=z['moic'],status=z['status']))
    ck('LBO sensitivity count',len(sens)==12)
    diligence=[dict(area=x,observation=y,request=z,status='OPEN') for x,y,z in [('Earnings','FY25 loss; FY26 turnaround','Monthly trial balance and exceptional support'),('Cash conversion','FY26 CFO negative','Receivable ageing and post-close collections'),('Working capital','Only two annual snapshots','24 monthly balances and seasonality'),('Debt','Restricted cash and guarantees not diligenced','Debt confirmations, leases and guarantees'),('Tax/legal','Not reviewed','Tax assessments, litigation and environmental matters'),('Commercial','Not reviewed','Customer concentration, product registrations, channel inventory'),('PPA','Disclosed goodwill; NCI residual only','Valuation report and identifiable intangible schedules')]]
    summary=[dict(metric=k,value=v) for k,v in [('fy26_operating_ebitda',new['operating_ebitda']),('fy26_cfo',new['cfo']),('normalised_ebitda',norm),('implied_full_equity',eq),('implied_ev_proxy',ev),('nwc_trueup',trueup),('goodwill',d['goodwill']),('ipo_post_equity',ipo[0]['post_equity_value']),('ipo_dilution',ipo[0]['dilution']),('lbo_irr',lsum['irr']),('lbo_moic',lsum['moic'])]]
    return dict(history=history,deal=deal,qoe=qoe,nwc=nwc,ppa=ppa,valuations=valuations,ma=ma,ipo=ipo,ipo_sensitivity=ipo_sensitivity,lbo_path=lpath,lbo_summary=[lsum],lbo_sensitivity=sens,diligence=diligence,assumptions=[dict(parameter=k,value=v,classification='ILLUSTRATIVE') for k,v in a.items()],sources=s,summary=summary,validation=checks)
def run(root=ROOT):
    root=Path(root);t=calculate(root);out=root/'output';out.mkdir(exist_ok=True);db=out/'fin360_m6.sqlite'
    with closing(sqlite3.connect(db)) as con,con:
        for name,rows in t.items():
            cols=list(rows[0]);
            with (out/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
            con.execute(f'DROP TABLE IF EXISTS "{name}"');types=['REAL' if any(isinstance(r[c],(int,float)) for r in rows) else 'TEXT' for c in cols];con.execute(f'CREATE TABLE "{name}" ('+','.join(f'"{c}" {typ}' for c,typ in zip(cols,types))+')');con.executemany(f'INSERT INTO "{name}" VALUES ('+','.join('?' for c in cols)+')',[[r[c] for c in cols] for r in rows])
    def render(v):return '' if v is None else f'{v:,.4f}' if isinstance(v,float) else html.escape(str(v))
    sections=[]
    for name,rows in t.items():
        if name=='assumptions':continue
        cols=list(rows[0]);sections.append(f'<section id="{name}"><h2>{name.replace("_"," ").title()}</h2><div class="scroll"><table><thead><tr>'+''.join('<th>'+html.escape(c)+'</th>' for c in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+render(r[c])+'</td>' for c in cols)+'</tr>' for r in rows)+'</tbody></table></div></section>')
    (out/'dashboard.html').write_text('<!doctype html><html><meta charset="utf-8"><title>FIN360 M6</title><style>body{font:15px Segoe UI,Arial;background:#0b1525;color:#e2e8f0;margin:0}header{padding:32px;background:#162438}main{padding:24px;max-width:1500px;margin:auto}section{background:#162438;padding:20px;margin:16px 0;border-radius:10px}h2{color:#5eead4}.scroll{overflow:auto}table{border-collapse:collapse;width:100%}th,td{padding:9px;text-align:left;border-bottom:1px solid #334155;white-space:nowrap}th{background:#0f3446}a{color:#5eead4;margin:8px;display:inline-block}small{color:#a3b3c8}</style><header><h1>FIN360 AI | 06 Transaction Advisory</h1><p>NACL acquisition and Advance Agrolife IPO | Educational research, not a fairness opinion</p><small>INR crore unless otherwise stated. Ratios are decimals. Forecast and financing assumptions are illustrative.</small></header><main><nav>'+''.join(f'<a href="#{n}">{n.replace("_"," ")}</a>' for n in t if n!='assumptions')+'</nav>'+''.join(sections)+'</main></html>',encoding='utf-8')
    print(f'PASS: {len(t["validation"])} checks | {len(t)} tables');return t
if __name__=='__main__':run()
