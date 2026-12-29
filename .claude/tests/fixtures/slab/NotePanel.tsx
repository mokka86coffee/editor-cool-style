import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Button, Field, Spinner } from '../kit';
import { useNotes } from '../hooks/useNotes';
import { formatDate, shorten } from '../util/text';
import type { Note, NoteFilter } from '../types';

const PAGE = 20;
const EMPTY: Note[] = [];

interface NotePanelProps {
    folder: string;
    filter?: NoteFilter;
    readOnly?: boolean;
    onPick: (note: Note) => void;
    onClose: () => void;
}

export const NotePanel = (props: NotePanelProps) => {
    const { folder, filter, readOnly, onPick, onClose } = props;

    const listRef = useRef<HTMLDivElement>(null);
    const timer = useRef(0);

    const [query, setQuery] = useState('');
    const [page, setPage] = useState(0);
    const [picked, setPicked] = useState<string | null>(null);

    const { notes, loading, error, reload } = useNotes(folder);

    const found = useMemo(() => {
        const q = query.trim().toLowerCase();
        const list = notes || EMPTY;
        if (!q) return list;
        return list.filter(n => n.title.toLowerCase().includes(q) || n.text.toLowerCase().includes(q));
    }, [notes, query]);

    const shown = useMemo(() => found.slice(0, (page + 1) * PAGE), [found, page]);

    const hasMore = shown.length < found.length;
    const isEmpty = !loading && found.length === 0;
    const canEdit = !readOnly && !loading;

    useEffect(() => {
        setPage(0);
        setPicked(null);
    }, [folder]);

    useEffect(() => {
        // reload when the filter changes, but not on every key
        clearTimeout(timer.current);
        timer.current = window.setTimeout(() => reload(filter), 250);
        return () => clearTimeout(timer.current);
    }, [filter, reload]);

    useEffect(function keepPickedInView() {
        if (!picked || !listRef.current) return;
        const row = listRef.current.querySelector(`[data-id="${picked}"]`);
        if (row) row.scrollIntoView({ block: 'nearest' });
    }, [picked]);

    const pick = useCallback((note: Note) => {
        setPicked(note.id);
        onPick(note);
    }, [onPick]);

    const more = () => {
        if (hasMore) setPage(page + 1);
    };

    function clear() {
        setQuery('');
        setPage(0);
        if (listRef.current) listRef.current.scrollTop = 0;
    }

    const onKey = (e: React.KeyboardEvent) => {
        if (e.key === 'Escape') {
            if (query) clear();
            else onClose();
        }
        if (e.key === 'Enter' && shown.length) pick(shown[0]);
    };

    if (error) {
        return (
            <div className="note-panel error">
                <p>{error.message}</p>
                <Button onClick={() => reload(filter)}>Повторить</Button>
            </div>
        );
    }

    if (loading && !notes) return <Spinner />;

    const head = (
        <header className="note-head">
            <Field value={query} onChange={setQuery} onKeyDown={onKey} placeholder="Найти" />
            {query && <Button kind="ghost" onClick={clear}>Сбросить</Button>}
        </header>
    );

    return (
        <section className="note-panel" data-folder={folder}>
            {head}
            <div className="note-list" ref={listRef}>
                {isEmpty && <p className="none">Ничего нет</p>}
                {shown.map(note => (
                    <article
                        key={note.id}
                        data-id={note.id}
                        className={note.id === picked ? 'row on' : 'row'}
                        onClick={() => pick(note)}
                    >
                        <h4>{shorten(note.title, 60)}</h4>
                        <time>{formatDate(note.at)}</time>
                        {canEdit && <Button kind="ghost" onClick={() => onPick(note)}>Изменить</Button>}
                    </article>
                ))}
            </div>
            {hasMore ? (
                <footer>
                    <Button onClick={more}>Ещё {found.length - shown.length}</Button>
                </footer>
            ) : (
                <footer className="end">Всего {found.length}</footer>
            )}
            {loading && <Spinner small />}
        </section>
    );
};
