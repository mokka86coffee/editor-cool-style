'use strict';
// ---- the heading of the file in «камин» (#kmHead, the first child of .ed-body): the name without its ending and «folder / file» under it. It goes with the code by the scroll itself. Loaded after captions.js, before paper.js ----
const kmHead = $('kmHead'), KM_HEAD = 112;                                                  // KM_HEAD: 34 of room, the name 34, 2, the path 21, 21 to the first line
const kmOn = () => !!SC().kamin && !edFull && !narrow;                                      // the layout of «камин»: not over the whole window, not in a narrow one
// the room for the heading (edPad, view.js): called by whatever may change it (kmBuild, kmDrop, setEdH, ovShow). The heading is put in before the scroll is moved
// and taken away after it. Its place is held by its own style, for the mark of the theme is gone before kmDrop comes; the browser must not move the scroll by itself meanwhile
function kmPad() {
  const n = kmOn() && !(typeof pk === 'object' && pk.view === 'over') ? KM_HEAD : 0; if (n === edPad) return;
  edBody.style.overflowAnchor = 'none';
  if (n) { kmHead.style.cssText = `display:block;height:${n}px`; edPadSet(n); } else { edPadSet(0); kmHead.style.cssText = ''; }
  void edBody.scrollTop; edBody.style.overflowAnchor = '';
  if (typeof mapLayout === 'function') mapLayout();
}
function kmTitle() {
  const f = cur ? base(cur.path) : '', dir = cur ? dirOf(cur.path) : '', dot = f.lastIndexOf('.'), [b, s] = kmHead.children;
  const name = dot > 0 ? f.slice(0, dot) : f, path = (dir ? dir + ' / ' : '') + f;
  if (b.textContent !== name) b.textContent = name; if (s.textContent !== path) s.textContent = path;
}
function kmRow() { if (SC().kamin) kmTitle(); }
on('tabs', kmRow);
