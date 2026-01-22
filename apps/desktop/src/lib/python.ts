import { spawn } from 'node:child_process';

export type PythonRunOptions = {
  pythonPath?: string;
  cwd?: string;
  env?: Record<string, string>;
};

export function buildPythonArgs(command: string, args: string[]) {
  return ['-m', 'resume_engine.cli', command, ...args];
}

export function runPythonCommand(command: string, args: string[], options: PythonRunOptions = {}) {
  const pythonPath = options.pythonPath ?? 'python';
  const child = spawn(pythonPath, buildPythonArgs(command, args), {
    cwd: options.cwd,
    env: { ...process.env, ...options.env }
  });

  return child;
}
