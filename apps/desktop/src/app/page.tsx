'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import clsx from 'clsx';
import { clearApiKey, loadApiKey, saveApiKey } from '../lib/keyStore';

const MIN_WIDTH = 120;
const MIN_HEIGHT = 24;
const MAX_HEIGHT = 180;

type PatchBox = {
  id: number;
  label: string;
  color: string;
  x: number;
  y: number;
  width: number;
  height: number;
  locked: boolean;
  promptTemplate: string;
  constraints: {
    minLength: number;
    maxLength: number;
    allowNumbers: boolean;
    allowedTools: string[];
  };
  retrieval: {
    topK: number;
  };
  status: 'red' | 'yellow' | 'green' | 'idle';
  beforeText: string;
  afterText: string;
};

type Mode = 'draw' | 'select';

const COLORS = ['#ff6b6b', '#4dabf7', '#51cf66', '#fcc419', '#845ef7'];

export default function HomePage() {
  const [apiKey, setApiKey] = useState<string | null>(null);
  const [apiInput, setApiInput] = useState('');
  const [mode, setMode] = useState<Mode>('draw');
  const [patches, setPatches] = useState<PatchBox[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [statusScreen, setStatusScreen] = useState('INSERT RESUME');
  const [hasResume, setHasResume] = useState(false);
  const previewRef = useRef<HTMLDivElement | null>(null);
  const dragRef = useRef<{ id: number; offsetX: number; offsetY: number } | null>(null);
  const drawRef = useRef<{ x: number; y: number } | null>(null);

  useEffect(() => {
    loadApiKey()
      .then((key) => {
        if (key) {
          setApiKey(key);
        }
      })
      .catch(() => null);
  }, []);

  const selectedPatch = useMemo(() => patches.find((patch) => patch.id === selectedId) ?? null, [patches, selectedId]);

  const handleKeySave = async () => {
    if (!apiInput.trim()) {
      return;
    }
    await saveApiKey(apiInput.trim());
    setApiKey(apiInput.trim());
    setApiInput('');
  };

  const handleKeySettings = async () => {
    const next = window.prompt('Update API key. Leave empty to clear.', '');
    if (next === null) return;
    if (!next.trim()) {
      clearApiKey();
      setApiKey(null);
      return;
    }
    await saveApiKey(next.trim());
    setApiKey(next.trim());
  };

  const handleMouseDown = (event: React.MouseEvent<HTMLDivElement>) => {
    if (!previewRef.current) return;
    const bounds = previewRef.current.getBoundingClientRect();
    const x = event.clientX - bounds.left + previewRef.current.scrollLeft;
    const y = event.clientY - bounds.top + previewRef.current.scrollTop;

    if (mode === 'draw') {
      drawRef.current = { x, y };
      const newPatch: PatchBox = {
        id: Date.now(),
        label: `Patch ${patches.length + 1}`,
        color: COLORS[patches.length % COLORS.length],
        x,
        y,
        width: MIN_WIDTH,
        height: MIN_HEIGHT,
        locked: false,
        promptTemplate: 'Rewrite this section for the target job description.',
        constraints: {
          minLength: 20,
          maxLength: 200,
          allowNumbers: false,
          allowedTools: []
        },
        retrieval: { topK: 5 },
        status: 'idle',
        beforeText: '',
        afterText: ''
      };
      setPatches((prev) => [...prev, newPatch]);
      setSelectedId(newPatch.id);
    }
  };

  const handleMouseMove = (event: React.MouseEvent<HTMLDivElement>) => {
    if (!previewRef.current) return;
    const bounds = previewRef.current.getBoundingClientRect();
    const x = event.clientX - bounds.left + previewRef.current.scrollLeft;
    const y = event.clientY - bounds.top + previewRef.current.scrollTop;

    if (mode === 'draw' && drawRef.current) {
      setPatches((prev) => {
        const next = [...prev];
        const patch = next[next.length - 1];
        const width = Math.max(MIN_WIDTH, x - drawRef.current!.x);
        const height = Math.min(MAX_HEIGHT, Math.max(MIN_HEIGHT, y - drawRef.current!.y));
        patch.width = width;
        patch.height = height;
        return next;
      });
    }

    if (mode === 'select' && dragRef.current) {
      setPatches((prev) =>
        prev.map((patch) => {
          if (patch.id !== dragRef.current!.id || patch.locked) {
            return patch;
          }
          return {
            ...patch,
            x: Math.max(0, x - dragRef.current!.offsetX),
            y: Math.max(0, y - dragRef.current!.offsetY)
          };
        })
      );
    }
  };

  const handleMouseUp = () => {
    drawRef.current = null;
    dragRef.current = null;
  };

  const handlePatchMouseDown = (event: React.MouseEvent<HTMLDivElement>, patch: PatchBox) => {
    event.stopPropagation();
    setSelectedId(patch.id);
    if (mode === 'select') {
      dragRef.current = {
        id: patch.id,
        offsetX: event.nativeEvent.offsetX,
        offsetY: event.nativeEvent.offsetY
      };
    }
  };

  const updatePatch = (id: number, updates: Partial<PatchBox>) => {
    setPatches((prev) => prev.map((patch) => (patch.id === id ? { ...patch, ...updates } : patch)));
  };

  const handleDelete = () => {
    if (selectedId === null) return;
    setPatches((prev) => prev.filter((patch) => patch.id !== selectedId));
    setSelectedId(null);
  };

  const handleGenerate = () => {
    if (!hasResume) {
      setStatusScreen('INSERT RESUME');
      return;
    }
    setStatusScreen('RESUME GENERATED');
    setPatches((prev) =>
      prev.map((patch) => ({
        ...patch,
        status: patch.promptTemplate.length > 0 ? 'green' : 'yellow',
        beforeText: patch.beforeText || 'Before text placeholder.',
        afterText: patch.afterText || 'Generated replacement text placeholder.'
      }))
    );
  };

  if (!apiKey) {
    return (
      <div className="key-gate">
        <div className="key-card">
          <h2>Enter your LLM API key</h2>
          <p>Resume Patcher RAG runs locally. Only your BYOK provider receives requests.</p>
          <input
            type="password"
            value={apiInput}
            onChange={(event) => setApiInput(event.target.value)}
            placeholder="sk-..."
          />
          <button onClick={handleKeySave}>Save key</button>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <button className="key-icon" onClick={handleKeySettings} title="API key settings">
        🔑
      </button>
      <section className="left-pane">
        <div className="left-toolbar">
          <button onClick={() => setMode('draw')} disabled={mode === 'draw'}>
            Draw box
          </button>
          <button onClick={() => setMode('select')} disabled={mode === 'select'}>
            Select
          </button>
          <button onClick={handleDelete} disabled={!selectedPatch}>
            Delete
          </button>
          <button
            onClick={() => selectedPatch && updatePatch(selectedPatch.id, { locked: !selectedPatch.locked })}
            disabled={!selectedPatch}
          >
            {selectedPatch?.locked ? 'Unlock' : 'Lock'}
          </button>
          <button
            onClick={() =>
              selectedPatch &&
              updatePatch(selectedPatch.id, {
                label: window.prompt('Patch label', selectedPatch.label) ?? selectedPatch.label
              })
            }
            disabled={!selectedPatch}
          >
            Rename
          </button>
          <button onClick={() => setHasResume((prev) => !prev)}>
            {hasResume ? 'Unload resume' : 'Load resume'}
          </button>
        </div>
        <div
          className="preview-area"
          ref={previewRef}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
        >
          {!hasResume && <div className="preview-placeholder">Resume preview will appear here.</div>}
          {patches.map((patch) => (
            <div
              key={patch.id}
              className={clsx('patch-box', patch.id === selectedId && 'selected')}
              style={{
                left: patch.x,
                top: patch.y,
                width: patch.width,
                height: patch.height,
                borderColor: patch.color
              }}
              onMouseDown={(event) => handlePatchMouseDown(event, patch)}
            />
          ))}
        </div>
      </section>
      <section className="right-pane">
        <div className="panel">
          <h3>RAG Panel</h3>
          <div className="card">
            <div className="row">
              <span className="badge">Vector store: local</span>
              <button>Rebuild index</button>
            </div>
            <div className="grid">
              <label>
                Embedding model
                <input type="text" defaultValue="text-embedding-3-small" />
              </label>
              <label>
                Generation model
                <input type="text" defaultValue="gpt-4o-mini" />
              </label>
            </div>
          </div>
          {patches.map((patch) => (
            <div key={patch.id} className="card">
              <div className="row">
                <span className="badge" style={{ border: `1px solid ${patch.color}` }}>
                  {patch.label}
                </span>
              </div>
              <label>
                Prompt template
                <textarea
                  value={patch.promptTemplate}
                  onChange={(event) => updatePatch(patch.id, { promptTemplate: event.target.value })}
                />
              </label>
              <div className="grid">
                <label>
                  Min length
                  <input
                    type="number"
                    value={patch.constraints.minLength}
                    onChange={(event) =>
                      updatePatch(patch.id, {
                        constraints: { ...patch.constraints, minLength: Number(event.target.value) }
                      })
                    }
                  />
                </label>
                <label>
                  Max length
                  <input
                    type="number"
                    value={patch.constraints.maxLength}
                    onChange={(event) =>
                      updatePatch(patch.id, {
                        constraints: { ...patch.constraints, maxLength: Number(event.target.value) }
                      })
                    }
                  />
                </label>
                <label>
                  Allowed tools (comma separated)
                  <input
                    type="text"
                    value={patch.constraints.allowedTools.join(', ')}
                    onChange={(event) =>
                      updatePatch(patch.id, {
                        constraints: {
                          ...patch.constraints,
                          allowedTools: event.target.value
                            .split(',')
                            .map((tool) => tool.trim())
                            .filter(Boolean)
                        }
                      })
                    }
                  />
                </label>
                <label>
                  Allow numbers
                  <input
                    type="checkbox"
                    checked={patch.constraints.allowNumbers}
                    onChange={(event) =>
                      updatePatch(patch.id, {
                        constraints: { ...patch.constraints, allowNumbers: event.target.checked }
                      })
                    }
                  />
                </label>
                <label>
                  Retrieval topK
                  <input
                    type="number"
                    value={patch.retrieval.topK}
                    onChange={(event) =>
                      updatePatch(patch.id, {
                        retrieval: { ...patch.retrieval, topK: Number(event.target.value) }
                      })
                    }
                  />
                </label>
              </div>
            </div>
          ))}
        </div>
        <div className="panel">
          <h3>Output Panel</h3>
          <button onClick={handleGenerate}>Generate</button>
          <div className="card">
            <strong>Status</strong>
            <p>{statusScreen}</p>
          </div>
          {patches.map((patch) => (
            <div key={patch.id} className="card">
              <div className="status-row">
                <span
                  className="status-light"
                  style={{ background: patch.status === 'idle' ? '#555' : patch.status }}
                />
                <strong>{patch.label}</strong>
              </div>
              <div>
                <p>Before</p>
                <div className="diff-block">{patch.beforeText || '—'}</div>
                <p>After</p>
                <div className="diff-block">{patch.afterText || '—'}</div>
              </div>
            </div>
          ))}
          <div className="card grid">
            <label>
              Destination folder
              <input type="text" placeholder="Select export folder" />
            </label>
            <label>
              Export PDF
              <input type="checkbox" defaultChecked={false} />
            </label>
            <button>Apply &amp; Export</button>
          </div>
        </div>
      </section>
    </div>
  );
}
