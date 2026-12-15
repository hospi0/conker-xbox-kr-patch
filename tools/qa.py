# -*- coding: utf-8 -*-
r"""번역 전수 점검 (2026-12-16, 하스피 «엑박판도 통일하고 번역 점검해봐») — 보고만, 고치지 않는다.
  N64판 C:\claude\project\conker-kr-patch\tools\qa.py 를 엑박 형식(trans/<씬>.json: en·jp·ko 줄 목록)으로 옮김.
  C:/claude/utils/kiwi-venv/Scripts/python tools/qa.py [--test]
  결과: work/review/qa_<항목>.tsv + 요약
  항목: 남은 일본어(글리프 재활용이라 화면에서 엉뚱한 한글로 나옴) · 남은 영문 · 토큰({..} §..§ %s <..>) ·
        부호 뒤 공백 · 조사 받침 · 붙여 쓴 띄어쓰기 · 이름 표기(N64판 대조) · 같은 원문 다른 번역
  --test = 일부러 틀린 예를 심어 검출률 확인"""
import collections, glob, io, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8')
OUT = os.path.join(ROOT, 'work', 'review')
SKIP = {'LocalisationSettings', 'basic_characters', 'JP_basic_characters'}
PUNCT = ',.!?;:…~！？、。'
TOK = re.compile(r'\{[A-Z_0-9]+\}|§[a-z_]+§|%[sd]|<[a-z]+>')
# N64판 표기(12-05 확정) ← 엑박판에서 다르게 쓴 것
NAMES = [('콩커', '컨커'), ('그레그', '그렉'), ('곰군', '테디즈'), ('판서', '표범 왕')]
Z = {'은': 1, '는': 0, '을': 1, '를': 0, '과': 1, '와': 0, '이': 1, '가': 0, '이랑': 1, '랑': 0, '이나': 1,
     '이란': 1, '란': 0, '이라는': 1, '라는': 0, '이라고': 1, '라고': 0, '이라면': 1, '라면': 0, '이라도': 1, '라도': 0,
     '이야': 1, '야': 0, '이에요': 1, '예요': 0, '이었': 1, '였': 0}
RO = {'으로': 1, '으로는': 1, '으로도': 1, '으로만': 1, '로': 0, '로는': 0, '로도': 0, '로만': 0}


def jong(ch): return (ord(ch) - 0xAC00) % 28 if '가' <= ch <= '힣' else None


def josa_bad(n, j):
    b = jong(n[-1])
    if b is None: return False
    if j in RO: return (b in (0, 8)) if RO[j] else (b not in (0, 8))
    if j.startswith('이') and len(j) > 1 and n.endswith('이'): return False
    return bool(b) != bool(Z[j])


def load():
    rows = []                                   # (씬[번호/줄], en, jp, ko)
    for p in sorted(glob.glob(os.path.join(ROOT, 'trans', '[!_]*.json'))):
        d = json.load(io.open(p, encoding='utf-8'))
        if d['scene'] in SKIP: continue
        for k, e in d['entries'].items():
            en, jp, ko = e.get('en') or [], e.get('jp') or [], e.get('ko') or []
            for i, kl in enumerate(ko):
                rows.append(('%s[%s/%d]' % (d['scene'], k, i), en[i] if i < len(en) else '', jp[i] if i < len(jp) else '', kl or ''))
    return rows


def main():
    from kiwipiepy import Kiwi
    kw = Kiwi()
    for w in '컨커 베리 로던트 테디즈 프랭키 버디 그렉 마빈 주가 팽지 배츄라 하인리히 우가 부가 랩터 헤이봇 곰군 판서'.split():
        kw.add_user_word(w, 'NNP', 0)
    test = '--test' in sys.argv
    rows = load()
    if test:
        rows += [('test[%d]' % i, '', j, k) for i, (j, k) in enumerate([
            ('', '컨커은 간다'), ('', '베리를와 우유'), ('', '돈를 줘'), ('', '집으로 간다로'), ('', '우유을 쏟았어'),
            ('', '나는집에간다'), ('', '너를보고싶어'), ('{RED}あ', '빨강'), ('', '남은 ひらがな'), ('', '좋아！ 가자')])]
    R = collections.defaultdict(list)
    for sid, en, jp, k in rows:
        if not k: continue
        flat = k.replace('\n', ' ')
        if re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', k):
            R['남은일본어'].append((sid, jp, k, ''.join(re.findall(r'[\u3040-\u30ff\u4e00-\u9fff]', k))))
        if re.search('[A-Za-z]{2,}', TOK.sub('', k)):
            R['남은영문'].append((sid, en, k))
        if sorted(TOK.findall(jp)) != sorted(TOK.findall(k)) and jp:
            R['토큰'].append((sid, jp, k))
        if re.search('[%s][ \u3000]+\\S' % re.escape(PUNCT), k):
            R['부호뒤공백'].append((sid, jp, k))
        for a, b in NAMES:
            if a in k: R['이름표기'].append((sid, k, '%s→%s(N64)' % (a, b)))
        for m in re.finditer(r'([가-힣]+?)(%s)(?=[\s\u3000,.!?…~！？]|$)' % '|'.join(sorted(list(Z) + list(RO), key=len, reverse=True)), flat):
            n, j = m.group(1), m.group(2)
            if not josa_bad(n, j): continue
            toks = kw.tokenize(n)
            if toks and toks[-1].tag.startswith(('NN', 'NP', 'NR', 'SL', 'XSN')) and toks[-1].start + toks[-1].len == len(n):
                R['조사'].append((sid, k, m.group(0)))
        for seg in re.finditer(r'[가-힣]+', flat):
            w = seg.group(0)
            if len(w) < 4: continue
            toks = kw.tokenize(w)
            for a, b in zip(toks, toks[1:]):
                if ((a.tag.startswith('J') or a.tag in ('EC', 'EF')) and b.tag.startswith(('NN', 'NP', 'VV', 'VA', 'MA', 'MM'))
                        and b.form not in ('하', '되', '시', '거', '것', '수', '줄', '때')):
                    R['띄어쓰기'].append((sid, k, w)); break
    g = collections.defaultdict(set)
    for sid, en, jp, k in rows:
        if k and jp and len(jp) <= 12:
            g[jp.strip(' \u3000')].add(re.sub(r'[\s\u3000,.!?…~！？]', '', k))
    for j, ks in sorted(g.items()):
        if len(ks) > 1 and j: R['같은원문'].append(('', j, ' / '.join(sorted(ks))))
    if test:
        for name in ('조사', '띄어쓰기', '토큰', '남은일본어', '부호뒤공백'):
            print(name, '심은 것 검출', [r[-1] if name != '토큰' else r[2] for r in R[name] if r[0].startswith('test')])
        return
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(os.path.join(OUT, 'qa_*.tsv')): os.remove(f)
    for name, lst in R.items():
        with io.open(os.path.join(OUT, 'qa_%s.tsv' % name), 'w', encoding='utf-8') as f:
            for r in lst: f.write('\t'.join(str(x).replace('\n', '\\n') for x in r) + '\n')
    print('줄', len(rows))
    for name, lst in sorted(R.items(), key=lambda x: -len(x[1])): print('  %-8s %d' % (name, len(lst)))


if __name__ == '__main__': main()
