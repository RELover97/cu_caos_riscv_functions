#!/usr/bin/env python3
"""Run actual binaries, compare exact output and exercise file arguments."""
import argparse, pathlib, subprocess, shlex, tempfile
p=argparse.ArgumentParser(); p.add_argument('--runner',default=''); p.add_argument('--dir',default='build'); a=p.parse_args()
root=pathlib.Path(a.dir).resolve(); runner=shlex.split(a.runner); cases=0
def check(name, data=b'', expected=b'', args=()):
    global cases
    r=subprocess.run([*runner,str(root/name),*map(str,args)],input=data,capture_output=True,timeout=20)
    assert (r.returncode,r.stdout)==(0,expected), (name,args,data,r.returncode,r.stdout,r.stderr,expected)
    cases+=1
for data,n in [(b'',0),(b'abc',0),(b'235 and $10',5),(b'0123456789',10),(b'\xff\x003\x809',2),(bytes(range(256)),10)]:
    check('count_digits',data,f'{n}\n'.encode())
with tempfile.TemporaryDirectory() as d:
    src=pathlib.Path(d)/'in'; dst=pathlib.Path(d)/'out'; src.write_bytes(b'12\x00\xff9')
    check('count_digits',args=(src,dst)); assert dst.read_bytes()==b'3\n'
for x,y in [(19,-6),(0,0),(-7,8),(2**63-1,0),(-2**63,0),(2**63-1,-1),(-2**63,1)]:
    v=(x-y+2**63)%2**64-2**63
    check('work',f'{x} {y}\n'.encode(),f'{v}\n'.encode())
for data in [b'',b'19',b'19 x']:
    check('work',data)
x,y=0,1
for n in range(13):
    check('fib',expected=f'{x}\n'.encode(),args=(n,)); x,y=y,x+y
for name,out in [('leaf',b'42\n'),('nested',b'41\n'),('dataptr',b'100\n200\n300\n400\n'),('hello',b'Hello, RISC-V!\n')]:
    if (root/name).exists(): check(name,expected=out)
print(f'OK: {cases} cases')
