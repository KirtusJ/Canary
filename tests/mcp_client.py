#!/usr/bin/env python3
"""Canary's tool server against the official client for Python. usage: mcp_client.py CANARY    needs: pip install mcp, gcc"""
import asyncio, base64, json, os, platform, subprocess, sys, tempfile
from mcp import Client, StdioServerParameters
canary = os.path.abspath(sys.argv[1])
SOURCE = """
#include <stdint.h>
#include <stddef.h>
uint32_t largest(const uint32_t *a, size_t n) { uint32_t m = a[0]; for (size_t i = 1; i < n; i++) if (a[i] > m) m = a[i]; return m; }
uint64_t twice(const uint32_t *a, size_t n) { extern uint64_t canary_sum_u32(const uint32_t *, size_t); return 2 * canary_sum_u32(a, n); }
void bad(uint32_t *a, size_t n) { for (size_t i = 0; i <= n; i++) a[i] = 0; }
"""
async def main():
    d = tempfile.mkdtemp()
    open(d + '/x.c', 'w').write(SOURCE)
    flags = ['-O2', '-ffunction-sections', '-fno-stack-protector', '-ffreestanding', '-fno-tree-loop-distribute-patterns'] + ([] if platform.machine() == 'aarch64' else ['-fcf-protection=none'])
    subprocess.run(['gcc', *flags, '-c', d + '/x.c', '-o', d + '/x.o'], check=True)
    obj = base64.b64encode(open(d + '/x.o', 'rb').read()).decode()
    count = 0
    def ok(x, what):
        nonlocal count
        count += 1
        if not x: print('WRONG:', what); sys.exit(1)
    async with Client(StdioServerParameters(command=canary, args=['mcp'])) as c:
        tools = {t.name for t in (await c.list_tools()).tools}
        ok(tools == {'functions', 'show', 'call', 'adopt', 'drop', 'graph'}, tools)
        async def ask(t, **a):
            r = await c.call_tool(t, a)
            return r.is_error, json.loads(r.content[0].text)
        e, r = await ask('functions', find='sum'); ok(not e and any(f['name'] == 'canary_sum_u32' for f in r['functions']), r)
        e, r = await ask('call', name='canary_sum_u32', arguments=[[1, 2, 3], 3]); ok(not e and r['result'] == 6, r)
        e, r = await ask('call', name='canary_sum_u32', arguments=[[1, 2, 3], 4]); ok(e and 'contract' in r['error'], r)
        e, r = await ask('call', name='canary_hex_write', arguments=['Fridtjof', 8, {'zero': 16}]); ok(not e and bytes(r['a2']).decode() == b'Fridtjof'.hex(), r)
        e, r = await ask('call', name='nothing', arguments=[]); ok(e, r)
        e, r = await ask('call', name='canary_sum_u32', arguments=[[1], 1], more=1); ok(e, r)
        largest = {'name': 'largest', 'in': [['a', 'read u32[n]'], ['n', 'size']], 'out': 'u32'}
        # Refused, because an array can be empty. The refusal says what is missing, and that becomes part of the contract.
        e, r = await ask('adopt', object=obj, contracts={'functions': [largest]}); ok(not e and r['reports'][0]['accepted'] is False and 'n - 1 >= 0' in json.dumps(r), r)
        largest['needs'] = ['n >= 1']
        e, r = await ask('adopt', object=obj, contracts={'functions': [largest]}); ok(not e and r['reports'][0]['accepted'] is True, r)
        e, r = await ask('call', name='largest', arguments=[[3, 9, 4], 3]); ok(not e and r['result'] == 9, r)
        e, r = await ask('call', name='largest', arguments=[[], 0]); ok(e, r)
        e, r = await ask('adopt', object=obj, contracts={'functions': [{'name': 'bad', 'in': [['a', 'write u32[n]'], ['n', 'size']]}]}); ok(not e and r['reports'][0]['accepted'] is False, r)
        # What a model believes does not help a wrong function.
        e, r = await ask('adopt', object=obj, contracts={'functions': [{'name': 'bad', 'in': [['a', 'write u32[n]'], ['n', 'size']], 'facts': [{'at': k, 'fact': 'r%d + 4 <= 4*n' % g} for k in range(0, 40) for g in (0, 1, 7)]}]}); ok(not e and r['reports'][0]['accepted'] is False, r)
        e, r = await ask('adopt', object=obj, contracts={'functions': [{'name': 'twice', 'in': [['a', 'read u32[n]'], ['n', 'size']], 'out': 'u64'}]}); ok(not e and r['reports'][0]['accepted'] is True, r)
        e, r = await ask('call', name='twice', arguments=[[5, 6], 2]); ok(not e and r['result'] == 22, r)
        e, g = await ask('graph'); ok(not e and any(f['name'] == 'twice' for f in g['nodes']), g)
        e, r = await ask('drop', name='canary_sum_u32'); ok(e, r)
        e, r = await ask('drop', name='twice'); ok(not e, r); after = r['time']
        e, r = await ask('call', name='twice', arguments=[[5, 6], 2]); ok(e, r)
        e, g1 = await ask('graph', at=after - 1); e, g2 = await ask('graph', at=after)
        ok(any(f['name'] == 'twice' for f in g1['nodes']) and not any(f['name'] == 'twice' for f in g2['nodes']), 'the graph over time')
        print(f'protocol {c.protocol_version}, {count} answers right')
asyncio.run(main())
