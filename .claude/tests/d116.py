# D116: Live on a React file in plain .js (JSX inside), as in a create-react-app project: the value next to `//?` is shown,
# and a missing import is reported on its line. Also: Live on a one-liner, switched on by Alt+L and by the menu item.
from beacon_test import *

HOC = '''import React, {useCallback, useRef, useEffect} from 'react';
import ResizeObserver from 'resize-observer-polyfill';
import {useNativeEvents} from '../shared/events/useNativeEvents';
import PropTypes from 'prop-types';

console.log(1111) //?
/** doc */
export function WithOnResizeHoc(Component) {
  function WithOnResize(props, ref) {
    return <div ref={ref}><Component {...props} /></div>;
  }
  WithOnResize.propTypes = {onResize: PropTypes.func};
  return React.forwardRef(WithOnResize);
}
'''
FILES = {'package.json': '{"name":"fe","version":"1.0.0"}\n',
         'node_modules/react/index.js': 'module.exports={createElement:(t,p,...c)=>({t,p,c}),useCallback:f=>f,useRef:()=>({}),useEffect:()=>{},forwardRef:f=>f}\n',
         'node_modules/prop-types/index.js': 'module.exports={func:{}}\n',
         'node_modules/resize-observer-polyfill/index.js': 'module.exports=function RO(){}\n',
         'app/shared/events/useNativeEvents.js': 'export function useNativeEvents(){}\n',
         'app/simple.js': 'const a = 1 + 1 //?\n',
         'app/hoc/WithOnResize.js': HOC,
         'app/hoc/MissRel.js': HOC.replace('../shared/events/useNativeEvents', '../shared/events/missing')}
NOTES = "cur && cur.lv ? [...cur.lv.items].map(([l, its]) => l + ' ' + its.map(i => i.kind + ':' + i.text.split('\\n')[0].slice(0, 60)).join(' | ')) : null"

srv = start(build(), project(FILES), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg)
    def run(name, cond, what, how='Alt+l'):
        open_file(pg, name); pg.focus('#ta')
        if how == 'click': pg.click('#liveBtn'); time.sleep(.15)
        else: key(pg, how)
        ok = waits(pg, cond, what, 20); notes = ev(pg, NOTES); key(pg, 'Alt+l'); return ok, notes
    ok, n = run('simple.js', "cur.lv && (cur.lv.items.get(1) || []).some(i => i.text === '2')", 'live 2')
    check('Alt+L: a one-liner shows 2', ok, n)
    ok, n = run('simple.js', "cur.lv && (cur.lv.items.get(1) || []).some(i => i.text === '2')", 'live 2', 'click')
    check('the live menu item: a one-liner shows 2', ok, n)
    ok, n = run('WithOnResize.js', "cur.lv && (cur.lv.items.get(6) || []).some(i => i.text === '1111')", 'live 1111')
    check('JSX in a .js file: 1111 next to console.log(1111) //?', ok, n)
    ok, n = run('MissRel.js', "cur.lv && (cur.lv.items.get(3) || []).some(i => i.kind === 'error' && /Cannot find module/.test(i.text))", 'error on 3')
    check('a missing relative import: the error on its line', ok, n)
done('d116')
