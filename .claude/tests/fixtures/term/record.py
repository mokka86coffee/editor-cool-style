# Records the streams for term_screen.py: real vim and less in a pty of 80×24, with a temporary HOME and a file of 100 lines. Run by hand, only when
# a new stream is needed:  python3 .claude/tests/fixtures/term/record.py
# <name>.bin: all the bytes. <name>.json: [{ at, rows, cur }]: what must be on the screen when "at" bytes have come. For vim the rows and the cursor
# are its own (screenstring(), written into a file by a silent key), for less they are counted from the lines of the file. Our model has no part in it.
import fcntl, json, os, pty, select, shutil, signal, struct, tempfile, termios, time
HERE = os.path.dirname(os.path.abspath(__file__)); COLS, ROWS = 80, 24
LINES = [f'line {i:03} ' + 'абв xyz ' * (i % 5) + '.' for i in range(1, 101)]
VIM = r'''
func! Dump()
  call writefile([json_encode([screenrow(), screencol(), map(range(1, &lines), {_, r -> join(map(range(1, &columns), {_, c -> screenstring(r, c)}), '')})])], $OUT)
endfunc
nnoremap <silent> <F5> :call Dump()<CR>
'''

def record(name, argv, steps):
    home = tempfile.mkdtemp(prefix='beacon-term-'); out = os.path.join(home, 'out')
    with open(os.path.join(home, 'lines.txt'), 'w') as f: f.write('\n'.join(LINES) + '\n')
    with open(os.path.join(home, 'dump.vim'), 'w') as f: f.write(VIM)
    pid, fd = pty.fork()
    if not pid:
        os.chdir(home); time.sleep(.2)                            # the size is set before the program begins
        os.execve(argv[0], argv, {'HOME': home, 'OUT': out, 'TERM': 'xterm-256color', 'PATH': '/usr/bin:/bin', 'LANG': 'en_US.UTF-8', 'LESSHISTFILE': '-'})
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', ROWS, COLS, 0, 0)); data = b''; marks = []
    def quiet(sec=.5):
        nonlocal data
        while select.select([fd], [], [], sec)[0]:
            try: b = os.read(fd, 65536)
            except OSError: return
            if not b: return
            data += b
    try:
        quiet(1.5)
        for keys, want in steps:
            os.write(fd, keys.encode()); quiet()
            if want == 'vim':
                os.write(fd, b'\x1b[15~'); quiet()
                with open(out) as f: r, c, rows = json.load(f)
                os.remove(out); marks.append({'at': len(data), 'rows': [x.rstrip() for x in rows], 'cur': [c - 1, r - 1]})
            elif want: marks.append({'at': len(data), 'rows': want[0], 'cur': want[1]})
    finally:
        os.close(fd)
        try:
            for _ in range(20):
                if os.waitpid(pid, os.WNOHANG)[0]: break
                time.sleep(.1)
            else: os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0)
        except ChildProcessError: pass
        shutil.rmtree(home, ignore_errors=True)
    with open(os.path.join(HERE, name + '.bin'), 'wb') as f: f.write(data)
    with open(os.path.join(HERE, name + '.json'), 'w') as f: json.dump(marks, f, ensure_ascii=False, indent=0)
    print(name, len(data), 'bytes', [m['at'] for m in marks])

if __name__ == '__main__':
    v = 'vim'
    record('vim', ['/usr/bin/vim', '-u', 'NONE', '-i', 'NONE', '-N', '-n', '--cmd', 'source dump.vim', 'lines.txt'], [
        ('', v), ('\x04', v), ('\x04', v), ('\x15', v), ('3\x05', v), ('2\x19', v), ('dd', v), ('3dd', v), ('onew строка\x1b', v), ('Oabove\x1b', v), ('u', v),
        (':split\r', v), ('\x04', v), ('5\x05', v), ('dd', v), (':only\r', v), ('G', v), ('gg', v), (':syntax on | set number list\r', v), ('\x04', v),
        (':q!\r', ([''] * ROWS, [0, 0]))])                       # the first screen was empty, its cursor in the corner
    # 'd' of less is 12 rows of 24: half the screen, rounded up
    page = lambda top, prompt=':': (LINES[top - 1:top + 22] + [prompt], [len(prompt), 23])
    record('less', ['/usr/bin/less', 'lines.txt'], [
        ('', page(1, 'lines.txt')), (' ', page(24)), (' ', page(47)), ('b', page(24)), ('k', page(23)), ('kk', page(21)), ('j', page(22)), ('d', page(34)), ('u', page(22)), ('G', page(78, '(END)')), ('g', page(1)),
        ('q', None)])
