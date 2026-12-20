# -*- coding: utf-8 -*-
"""金徽酒：2026-12-15教师周检定向补交。

只新增金徽酒2025年报（更正版）PDF物理第9页与第17页的12条已对照来源文本重构的表格行。
保持原来的10题及其他知识块不变。使用原项目rag_core.HybridIndex真正检索，保存完整出处。

源：金徽酒2025年年度报告（更正版），2026-10-28发布：
https://static.cninfo.com.cn/finalpage/2026-10-28/1225631794.PDF
纠正公告：2026-10-28前五大客户的统计口径修正，不影响财务报表：
https://static.cninfo.com.cn/finalpage/2026-10-28/1225631783.PDF

执行：python code/complete_jinhui_teacher_20261215.py preview
      python code/complete_jinhui_teacher_20261215.py apply
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'data' / 'chunks' / 'all_chunks.jsonl'
OUT = ROOT / 'data' / 'rebuilt' / 'teacher_20261215_jinhui'
PREVIEW = OUT / 'all_chunks.preview.jsonl'
MANIFEST = OUT / 'preview_manifest.json'
PROOF = OUT / '金徽酒_默认入口真实召回验收.json'
PROOF_MD = OUT / '金徽酒_默认入口真实召回验收.md'
SOURCE = 'https://static.cninfo.com.cn/finalpage/2026-10-28/1225631794.PDF'
NOTICE = 'https://static.cninfo.com.cn/finalpage/2026-10-28/1225631783.PDF'
TAG = 'teacher_20261215_jinhui_official_corrected'
ID_PREFIX = 'JINHUI_CORRECTED2025_P'
COMPANY = '金徽酒'

# 已与2026-10-28官方更正版年报中PDF物理第9页及第17页文本逐项对照。
# 第9页：季度数据表，单位为元。
QUARTERLY = [
 ('营业收入', '1,108,302,532.78', '651,155,047.08', '546,160,089.97', '612,854,925.95'),
 ('归属于上市公司股东的净利润', '233,794,429.79', '64,483,433.21', '25,499,937.10', '30,608,938.51'),
 ('经营活动产生的现金流量净额', '269,119,556.23', '51,953,469.67', '-37,891,381.97', '196,958,351.48'),
]
# 第17页：利润表及现金流量表相关科目变动分析表，单位为元，变动比例列单位%。
PROFIT_AND_CASH = [
 ('营业收入', '2,918,472,595.78', '3,021,264,528.01', '-3.40'),
 ('营业成本', '1,074,912,757.42', '1,180,600,463.41', '-8.95'),
 ('销售费用', '630,319,790.74', '595,966,178.01', '5.76'),
 ('管理费用', '310,675,048.56', '304,412,363.99', '2.06'),
 ('财务费用', '-9,671,638.22', '-19,385,096.42', '50.11'),
 ('研发费用', '39,575,808.53', '54,346,659.07', '-27.18'),
 ('经营活动产生的现金流量净额', '480,139,995.41', '557,983,904.10', '-13.95'),
 ('投资活动产生的现金流量净额', '-393,543,256.88', '-333,460,616.41', '-18.02'),
 ('筹资活动产生的现金流量净额', '45,343,099.50', '-401,705,108.02', '111.29'),
]

QUESTIONS = [
 '金徽酒2025年销售费用是多少？和2024年相比变动了多少？',
 '金徽酒2025年分季度营业收入分别是多少？',
]


def sha(path):
 h = hashlib.sha256()
 with Path(path).open('rb') as f:
  for data in iter(lambda: f.read(1024 * 1024), b''):h.update(data)
 return h.hexdigest()


def read_jsonl(path):
 rows = []
 with Path(path).open('r', encoding='utf-8-sig') as f:
  for i,line in enumerate(f,1):
   if line.strip():
    try:row = json.loads(line)
    except Exception as e:raise ValueError(f'{path}第{i}行JSON格式错误: {e}') from e
    if not isinstance(row, dict):raise ValueError(f'{path}第{i}行不是JSON对象')
    rows.append(row)
 return rows


def atomic_jsonl(path, rows):
 path.parent.mkdir(parents=True,exist_ok=True)
 temp = path.with_name(path.name+'.tmp')
 with temp.open('w',encoding='utf-8',newline='\n') as f:
  for r in rows:f.write(json.dumps(r,ensure_ascii=False)+'\n')
 os.replace(temp,path)


def save_json(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def numeric_cross_checks():
    # 四个季度合计，与第17页营业收入和经营现金流、第8页归母净利润吻合。
    expectations = {
      '营业收入': '2,918,472,595.78',
      '归属于上市公司股东的净利润': '354,386,738.61',
      '经营活动产生的现金流量净额': '480,139,995.41',
    }
    for cells in QUARTERLY:
        actual = sum(Decimal(s.replace(',', '')) for s in cells[1:])
        expected = Decimal(expectations[cells[0]].replace(',', ''))
        if actual != expected:
            raise RuntimeError(f'季度数据不能与2025年度总额勾稽：{cells[0]}，{actual}!={expected}')
    annual = {x[0]: x[1] for x in PROFIT_AND_CASH}
    for label in ('营业收入', '经营活动产生的现金流量净额'):
        if annual[label] != expectations[label]:
            raise RuntimeError('第17页年度数据与第9页季度合计不一致：'+label)



def rows_12():
 numeric_cross_checks()
 out=[]
 groups=[
  (9,'第二节 公司简介和主要财务指标 / 九、2025年分季度主要财务数据',
   '2025年分季度主要财务数据（单位：元）',
   ['项目','第一季度（1-3 月份）','第二季度（4-6 月份）','第三季度（7-9 月份）','第四季度（10-12 月份）'],QUARTERLY),
  (17,'第三节 管理层讨论与分析 / 五、报告期内主要经营情况 / （一）主营业务分析 / 1、利润表及现金流量表相关科目变动分析表',
   '利润表及现金流量表相关科目变动分析表（金额单位：元；变动比例单位：%）',
   ['科目','本期数（2025年）','上年同期数（2024年）','变动比例（%）'],PROFIT_AND_CASH),
 ]
 for page,section,table,columns,data in groups:
  for i,cells in enumerate(data,1):
   if len(cells)!=len(columns):raise AssertionError('列数与单元格数不一致')
   rid=f'{ID_PREFIX}{page:03d}_ROW{i:03d}'
   out.append({
    'chunk_id':rid,'company':COMPANY,'report':'2025年年度报告（2026-10-28更正版）',
    'page':page,'pdf_page':page,'kind':'pdf_table_row','section':section,
    'table_title':table,'column_names':list(columns),'cells':list(cells),
    'row_index':i,'row_label':cells[0],
    'text': f'公司：{COMPANY}；报告：2025年年度报告（更正版）；章节：{section}；PDF物理页：{page}。\n'
            + f'表格：{table}。\n列名：'+' | '.join(columns)+'\n数据行：'+' | '.join(cells),
    'source_url':SOURCE,'correction_notice_url':NOTICE,
    'source_version':'2026-10-28发布的2025年年度报告（更正版）',
    'rebuild_tag':TAG,'verification_status':'official_corrected_pdf_text_checked_pages_9_and_17',
    'review_scope':'仅PDF物理第9页三条季度行及第17页九条科目行；不代表全报告已人工复核',
    'needs_review':False,
   })
 assert len(out)==12 and [x['page'] for x in out].count(9)==3 and [x['page'] for x in out].count(17)==9
 return out


def provenance_check(rows):
 ids=set()
 for x in rows:
  if x['chunk_id'] in ids: raise ValueError('新候选存在重复chunk_id')
  ids.add(x['chunk_id'])
  for name in ['company','section','source_url','row_label','text']:
   if not x.get(name):raise ValueError('新候选缺少字段: '+name)
  if x['company']!=COMPANY or x['kind']!='pdf_table_row' or len(x['cells'])!=len(x['column_names']):
   raise ValueError('候选数据格式/公司不匹配: '+x['chunk_id'])
  if x['cells'][0]!=x['row_label'] or x['page'] not in (9,17):raise ValueError('候选来源错误')


def old_candidates_note():
 original=ROOT/'data'/'rebuilt'/'teacher_v4'/'companies'/'金徽酒'/'2025重建表格行块.jsonl'
 if not original.exists():return {'status':'missing_optional_v4_candidate_file','note':'此次12条来自官方更正版逐项整理，不依赖旧v4提取质量'}
 rs=read_jsonl(original)
 return {'status':'v4_candidate_file_found','path':str(original),'old_count':len(rs),
         'page_counts':{'9':sum(x.get('page')==9 or x.get('pdf_page')==9 for x in rs),
                        '17':sum(x.get('page')==17 or x.get('pdf_page')==17 for x in rs)},
         'note':'旧v4数据仅用于追溯，使用经官方更正版核对的精确值入库，不直接复制未核验候选'}


def merge_safe(current,new):
 ids={str(r.get('chunk_id')) for r in current}
 by_key={}
 for r in current:
  if r.get('company')==COMPANY and r.get('kind')=='pdf_table_row':
   k=(int(r.get('pdf_page',r.get('page',0)) or 0),str(r.get('row_label','')))
   by_key.setdefault(k,[]).append(r)
 add=[];skipped=[]
 for r in new:
  k=(r['page'],r['row_label'])
  if r['chunk_id'] in ids:
   existing=next(x for x in current if x.get('chunk_id')==r['chunk_id'])
   if existing.get('cells')!=r['cells'] or existing.get('source_url')!=r['source_url']:
    raise RuntimeError('同名块的内容不同，停止避免覆盖: '+r['chunk_id'])
   skipped.append(r['chunk_id']);continue
  if k in by_key:
   # 防止静默共存两个不同版本或互相矛盾的相同来源行
   if any(x.get('cells')!=r['cells'] for x in by_key[k]):
    raise RuntimeError(f'默认库存在金徽酒PDF第{k[0]}页「{k[1]}」数据不同的表格行，请先核对版本；本程序未覆盖任何文件')
   skipped.append(r['chunk_id']+'(同来源行已存在)');continue
  add.append(r);ids.add(r['chunk_id']);by_key.setdefault(k,[]).append(r)
 return current+add,add,skipped


def actual_retrieval(path):
 sys.path.insert(0,str(ROOT/'code'))
 from rag_core import load_chunks,HybridIndex,retrieve_question
 indexed=load_chunks(path)
 expected={x['chunk_id'] for x in rows_12()}
 present={x['chunk_id'] for x in indexed}
 # 如果已有相同内容不同ID，必须至少保留一条和金徽酒对应且可追溯的行
 original=rows_12()
 for x in original:
  matches=[r for r in indexed if r.get('company')==COMPANY and r.get('kind')=='pdf_table_row'
           and int(r.get('page',0) or 0)==x['page'] and r.get('row_label')==x['row_label']
           and r.get('cells')==x['cells'] and r.get('column_names')==x['column_names']]
  if not matches:raise RuntimeError('合并后缺少真实金徽酒行: '+x['chunk_id'])
 idx=HybridIndex(indexed,mode='tfidf')
 checks=[]
 for q in QUESTIONS:
  evidence,req,missing=retrieve_question(idx,q,required_companies=[COMPANY],single_top_k=6)
  results=[]
  for i,e in enumerate(evidence,1):
   results.append({
    'rank':i,'chunk_id':e.get('chunk_id'),'company':e.get('company'),
    'section':e.get('section'),'pdf_page':e.get('pdf_page',e.get('page')),
    'kind':e.get('kind'),'table_title':e.get('table_title'),
    'column_names':e.get('column_names'),'row_label':e.get('row_label'),
    'cells':e.get('cells'),'source_url':e.get('source_url'),
    'source_version':e.get('source_version'),
    'text_excerpt':str(e.get('text',''))[:700],
   })
  new_hits=[x for x in results if str(x['chunk_id']).startswith(ID_PREFIX)]
  checks.append({'question':q,'method':'rag_core.HybridIndex(mode=tfidf); retrieve_question(single_top_k=6)',
                 'hits_top6':results,'new_table_hits_top6':new_hits,'number_of_new_hits':len(new_hits)})
  print('[实际检索]',q,'| 新增金徽酒表格行 Top6 命中',len(new_hits),'条',flush=True)
 if not any(x['number_of_new_hits'] for x in checks):
  raise RuntimeError('金徽酒新增表格行未进入任何真实查询的Top6；拒绝标记为验收成功，请检查检索器')
 return checks


def make_md(proof):
 lines=['# 金徽酒2025年报更正版：默认索引实际召回验收','',
  '> 仅补上老师2026-12-15周检指出的金徽酒缺口；没有重新生成10题及截图。','',
  f'- 默认知识库：`data/chunks/all_chunks.jsonl`',
  f'- 入库前：{proof["old_count"]} 条；本次新增：{proof["new_count"]} 条；入库后：{proof["merged_count"]} 条',
  f'- 旧库备份：`{proof.get("backup", "仅预览，无备份")}`',
  '- 检索方法：原项目 `rag_core.HybridIndex`，离线 TF-IDF + BM25 / RRF，非手工挑选、非大模型编造。',
  f'- 官方更正版PDF：{SOURCE}',
  f'- 2026-10-28更正公告：{NOTICE}；仅前五名客户数据更正，不涉及所选两张财务数据表。','',
  '## 真实查询的Top6出处（包含不命中结果）','']
 for c in proof['retrieval']:
  lines.extend([f'**问题：** {c["question"]}',f'**新增行命中数：** {c["number_of_new_hits"]}',''])
  for h in c['hits_top6']:
   if h['chunk_id'] and str(h['chunk_id']).startswith(ID_PREFIX):
    lines.extend([f'- **排名{h["rank"]}，命中新增表格行**：`{h["chunk_id"]}`',
      f'  - 公司：{h["company"]}；章节：{h["section"]}；PDF物理页：{h["pdf_page"]}',
      f'  - 表名：{h["table_title"]}',
      f'  - 列名：{" | ".join(h["column_names"] or [])}',
      f'  - 数据行：{" | ".join(h["cells"] or [])}',
      f'  - 来源：{h["source_url"]}'])
   else:lines.append(f'- 排名{h["rank"]}：`{h["chunk_id"]}`（{h["kind"] or "原正文块"}，PDF第{h["pdf_page"]}页）')
  lines.append('')
 lines.extend(['## 本次接入行块覆盖范围','',
  '- 金徽酒：PDF物理第9页“2025年分季度主要财务数据”3行；第17页“利润表及现金流量表相关科目变动分析表”9行。',
  '- 与原v4提取的“12条候选”不同，本次数值、年份及列名依据官方更正版重新核对；不直接复用可能有断字/数字错位的候选。',
  '- 只证明真实默认检索能召回；不宣称原10题答案全正确，也不宣称全225页均已重建。',
  '- 原10题、截图、一页结论均未更改。',''])
 return '\n'.join(lines)


def preview():
 if not DEFAULT.exists():raise FileNotFoundError('未找到默认知识库：'+str(DEFAULT))
 existing=read_jsonl(DEFAULT)
 if len(existing)<3000:raise RuntimeError('默认库条数明显偏少；请确认指向提交过的项目，不允许覆盖小型测试文件')
 new=rows_12();provenance_check(new)
 merged,added,skipped=merge_safe(existing,new)
 OUT.mkdir(parents=True,exist_ok=True)
 atomic_jsonl(PREVIEW,merged)
 retrieved=actual_retrieval(PREVIEW)
 report={'mode':'preview_only','generated_at':datetime.now().isoformat(timespec='seconds'),
         'default_path':str(DEFAULT),'default_sha256_before':sha(DEFAULT),
         'preview_sha256':sha(PREVIEW),'old_count':len(existing),'new_count':len(added),
         'merged_count':len(merged),'target_rows':12,'candidate_v4':old_candidates_note(),
         'added_ids':[x['chunk_id'] for x in added],'skipped_ids':skipped,
         'source_url':SOURCE,'retrieval':retrieved,
         'limitations':['查询真实Top6检索并不意味着大模型生成结果已经被核查','仅审核了两张表的12条行数据，非整份年报']}
 save_json(MANIFEST,report)
 (OUT/'金徽酒_来源行块_12条.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in new),encoding='utf-8')
 (OUT/'金徽酒_预览检索记录.md').write_text(make_md(report),encoding='utf-8')
 print(f'[预览成功] 默认库{len(existing)}条 + 本次新增加{len(added)}条 = {len(merged)}条；尚未修改原库。',flush=True)
 print('[接下来运行] 11_APPLY_VERIFY.bat（确认输入YES），实际验收材料会在：',OUT,flush=True)


def apply():
 if not MANIFEST.exists() or not PREVIEW.exists():raise FileNotFoundError('请先运行10_PREVIEW.bat，且确认预览成功。')
 report=json.loads(MANIFEST.read_text(encoding='utf-8'))
 if report.get('mode')!='preview_only':raise RuntimeError('预览报告状态不正确，请重新运行10。')
 if sha(DEFAULT)!=report['default_sha256_before']:
  raise RuntimeError('本地默认库自预览之后发生变化；不允许直接覆盖，请先重新运行10。')
 if sha(PREVIEW)!=report['preview_sha256']:
  raise RuntimeError('预览知识库在校验后发生变化；请先重新运行10。')
 print('仅向默认知识库接入金徽酒PDF第9/17页共12条可信表格行；其他公司不改动。',flush=True)
 if input('确认备份并正式接入请键入 YES：').strip()!='YES':print('已取消，未修改默认库');return
 stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
 backup=DEFAULT.with_name('all_chunks_before_jinhui_20261215_'+stamp+'.jsonl')
 shutil.copy2(DEFAULT,backup)
 pending=DEFAULT.with_name('all_chunks.jinhui.pending.jsonl')
 try:
  shutil.copy2(PREVIEW,pending)
  os.replace(pending,DEFAULT)
  retrieved=actual_retrieval(DEFAULT)
 except Exception:
  if backup.exists():shutil.copy2(backup,DEFAULT)
  if pending.exists():pending.unlink()
  print('[失败] 已尝试自动恢复原库：',backup,flush=True)
  raise
 proof={**report,'mode':'applied_verified','backup':str(backup),
        'default_sha256_after':sha(DEFAULT),'verified_at':datetime.now().isoformat(timespec='seconds'),
        'retrieval':retrieved}
 save_json(PROOF,proof)
 PROOF_MD.write_text(make_md(proof),encoding='utf-8')
 print(f'[成功] 金徽酒12条行均已在默认库可读；本次新增加{report["new_count"]}条；最终共{report["merged_count"]}条。',flush=True)
 print('[上传GitHub只需要更新] data/chunks/all_chunks.jsonl',flush=True)
 print('[上传GitHub实际召回证明] '+str(PROOF_MD),flush=True)
 print('[另建议上传] '+str(PROOF),flush=True)
 print('[需要重启已打开的问答页面，让它重新读取默认库]',flush=True)


def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('command',choices=['preview','apply'])
 args=parser.parse_args()
 try:
  preview() if args.command=='preview' else apply()
 except Exception as e:
  print('\n[失败，不代表完成] '+str(e),file=sys.stderr,flush=True)
  raise

if __name__=='__main__':main()
