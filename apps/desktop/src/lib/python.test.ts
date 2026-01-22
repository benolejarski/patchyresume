import { describe, it, expect } from 'vitest';
import { buildPythonArgs } from './python';

describe('buildPythonArgs', () => {
  it('builds args for python cli', () => {
    const args = buildPythonArgs('init', ['--app-data-dir', '/tmp/app']);
    expect(args).toEqual(['-m', 'resume_engine.cli', 'init', '--app-data-dir', '/tmp/app']);
  });
});
