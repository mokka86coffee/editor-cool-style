import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { fetchSessions, sendEvent, type SessionRecord, type SearchOptions } from '../api/sessions';
import { useDebouncedValue } from '../hooks/useDebouncedValue';

type Props = { serverUrl: string; sessionToken: string; onSelect?: (record: SessionRecord) => void; initialQuery?: string };

const PAGE_SIZE = 40;
const sortByStart = (a: SessionRecord, b: SessionRecord) => new Date(b.startedAt).getTime() - new Date(a.startedAt).getTime();

export function SessionList({ serverUrl, sessionToken, onSelect, initialQuery = '' }: Props) {
  const [searchQuery, setSearchQuery] = useState(initialQuery);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [sessions, setSessions] = useState<SessionRecord[]>([]);
  const [settled, setSettled] = useState(false);
  const [sequence, setSequence] = useState(0);
  const listRef = useRef<HTMLUListElement>(null);
  const debounced = useDebouncedValue(searchQuery, 250);

  useEffect(() => {
    let cancelled = false;
    const options: SearchOptions = { query: debounced.trim(), limit: PAGE_SIZE, offset: sequence * PAGE_SIZE, includeArchived: false };
    setSettled(false);
    fetchSessions(serverUrl, sessionToken, options)
      .then(found => { if (!cancelled) { setSessions(prev => (sequence === 0 ? found : [...prev, ...found]).sort(sortByStart)); setSettled(true); } })
      .catch(error => { if (!cancelled) { console.error('could not load the sessions for the list view', error); setSettled(true); } });
    return () => { cancelled = true; };
  }, [serverUrl, sessionToken, debounced, sequence]);

  const selected = useMemo(() => sessions.find(s => s.id === selectedId) ?? null, [sessions, selectedId]);

  const select = useCallback((record: SessionRecord) => {
    setSelectedId(record.id);
    sendEvent(serverUrl, sessionToken, { type: 'session-selected', id: record.id, at: Date.now(), source: 'list' });
    onSelect?.(record);
  }, [serverUrl, sessionToken, onSelect]);

  const onScroll = useCallback((event: React.UIEvent<HTMLUListElement>) => {
    const el = event.currentTarget;
    if (settled && el.scrollTop + el.clientHeight > el.scrollHeight - 120) setSequence(n => n + 1);
  }, [settled]);

  function handleKey(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Escape') { setSearchQuery(''); return; }
    /*CARET*/
  }

  return (
    <section className="session-list" aria-busy={!settled}>
      <input className="session-search" value={searchQuery} onChange={e => setSearchQuery(e.target.value)} onKeyDown={handleKey} placeholder="Search sessions by title, owner or tag" />
      <ul ref={listRef} onScroll={onScroll} className="session-items">
        {sessions.map(record => (
          <li key={record.id} className={record.id === selectedId ? 'session-item is-selected' : 'session-item'} onClick={() => select(record)}>
            <strong>{record.title}</strong> <span className="session-owner">{record.owner}</span> <time dateTime={record.startedAt}>{new Date(record.startedAt).toLocaleString()}</time>
          </li>
        ))}
      </ul>
      {selected && <footer className="session-footer">Selected: {selected.title} · {selected.tags.join(', ')}</footer>}
      {!settled && <p className="session-loading">Loading…</p>}
    </section>
  );
}
