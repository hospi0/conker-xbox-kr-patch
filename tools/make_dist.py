# -*- coding: utf-8 -*-
r"""배포 묶음 — 원본 xiso 통째 xdelta (2026-12-16 하스피 «엑스박스도 통째 xdelta로 만들어 앞으로»)
  dist/<NAME>/ : <NAME>.xdelta + xdelta.exe + readme.txt(CP949) + 한글패치_적용.bat(CP949) → dist/<NAME>.zip
  원본 = 사용자가 가진 xiso(SRC) · 결과 = build_kr.py --iso 가 만든 F: 설치본(OUT)
  검증: 원본 → xdelta 적용 → md5 = 설치본 md5. readme «패치md5» = 결과 이미지 md5(xdelta 파일 md5 아님, 끝에서 기계 확인).
  ★예전 «파일별 xdelta + extract-xiso 로 다시 묶기»는 금지 — extract-xiso -c 결과 md5 가 매번 달라 패치md5 를 못 적는다.
  python tools/make_dist.py"""
import hashlib, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

VER = 'v0.9'
XDELTA = r'C:\claude\utils\xdelta.exe'
SRC = r'D:\hospi\My Documents\한글패치\xbox\xbox\Conker - Live & Reloaded (Japan, Korea) (En,Ja,Fr,De,Es,It).xiso'   # 원본(읽기만)
OUT = r'F:\hospi\roms\xbox roms\Conker - Live & Reloaded (K).xiso'                                                    # 빌드 결과 = 설치본
NAME = 'conker-xbox_KR_' + VER
TITLE = 'Conker: Live & Reloaded (Xbox 일본·한국판) 한글 패치 ' + VER

README = """{src} 에 패치하시면 됩니다.

원본md5 : {o}
패치md5 : {d}

입니다


{title}
{line}

[ 적용 방법 ]

  1) 원본 xiso 파일을 이 폴더에 복사
  2) 한글패치_적용.bat 실행 → 이름 끝에 [KR] 이 붙은 파일이 만들어집니다

  직접 적용:
    xdelta.exe -d -s "원본 xiso" "{name}.xdelta" "결과 파일"
  (Delta Patcher 같은 xdelta3 GUI 도구로 적용해도 됩니다. 원본이 다르면 xdelta 가 적용을 거부합니다.)


[ 언어 설정 ]

  본체·에뮬레이터 언어와 상관없이 한글이 나옵니다.
  (한글은 일본어 칸에 얹었고, 실행 파일이 언제나 일본어를 고르도록 고쳤습니다)


[ v0.9 바뀐 점 ]

  - 본체 언어 설정 없이 한글 표시 (default.xbe 수정)
  - 이름 표기를 N64판과 통일: 컨커 / 테디즈 / 그렉 / 표범 왕
  - 문장부호 뒤 공백 정리, 장음 기호 등 번역 점검 수정
  - 배포 방식을 이미지 통째 패치로 바꿈(예전 파일별 패치·폴더 풀기 필요 없음)


[ 알려진 점 ]

  - 그림 안의 글자(팁 화면 등)와 스태프 롤은 원문 그대로입니다.
  - 예전 버전의 세이브스테이트는 쓰지 말고 게임 안 세이브로 이어 하세요.
"""
BAT = r"""@echo off
chcp 949 >nul
set "XD=%~dp0xdelta.exe"
set OK=0
if exist "%~dp0{src}" (
  "%XD%" -d -f -s "%~dp0{src}" "%~dp0{patch}" "%~dp0{kout}"
  if errorlevel 1 (
    echo   [오류] 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
  ) else (
    echo   완료: "{kout}"
    set OK=1
  )
)
if "%OK%"=="0" echo   [오류] 원본 xiso 파일을 이 폴더에 넣어 주세요 - readme 참고.
pause
"""


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest().upper()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = os.path.join(ROOT, 'dist', NAME)
    if os.path.isdir(d): shutil.rmtree(d)
    os.makedirs(d)
    src = os.path.basename(SRC); patch = NAME + '.xdelta'; pp = os.path.join(d, patch)
    subprocess.run([XDELTA, '-e', '-9', '-B', '1073741824', '-f', '-s', SRC, OUT, pp], check=True)
    chk = os.path.join(os.environ.get('TEMP', d), '_conker_check.xiso')
    subprocess.run([XDELTA, '-d', '-f', '-s', SRC, pp, chk], check=True)
    o, want, got = md5(SRC), md5(OUT), md5(chk)
    os.remove(chk)
    assert got == want, ('패치 적용 결과가 설치본과 다름', got, want)
    print('원본md5 %s → 패치md5 %s · %s %d B' % (o, want, patch, os.path.getsize(pp)), flush=True)
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    readme = README.format(src=src, o=o, d=want, title=TITLE, line='=' * 60, name=NAME)
    assert ('패치md5 : ' + want) in readme and md5(pp) not in readme
    open(os.path.join(d, 'readme.txt'), 'wb').write(readme.replace('\n', '\r\n').encode('cp949'))
    kout = src[:-5] + ' [KR].xiso'
    open(os.path.join(d, '한글패치_적용.bat'), 'wb').write(BAT.format(src=src, patch=patch, kout=kout).replace('\n', '\r\n').encode('cp949'))
    z = os.path.join(ROOT, 'dist', NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(d)): zf.write(os.path.join(d, f), NAME + '/' + f)
    print('✅', d)
    for f in sorted(os.listdir(d)): print('  %-48s %12d' % (f, os.path.getsize(os.path.join(d, f))))
    print('  zip %s %d B · md5 %s' % (os.path.basename(z), os.path.getsize(z), md5(z)))


if __name__ == '__main__':
    main()
