import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import path from 'node:path'

const root = fileURLToPath(new URL('../', import.meta.url))
const python = path.join(
  root,
  '.venv',
  process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
)
const commands = {
  dev: ['-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1', '--port', '8000'],
  test: ['-m', 'pytest', 'backend/tests', '-q'],
  preflight: ['-m', 'backend.scripts.collect_one'],
  'model-check': ['-m', 'backend.scripts.check_model'],
}
const command = commands[process.argv[2]]
if (!command || !existsSync(python)) {
  console.error('请先创建项目 .venv 并安装 backend/requirements-lock.txt。')
  process.exit(1)
}
const child = spawn(python, ['-X', 'utf8', ...command, ...process.argv.slice(3)], {
  cwd: root,
  stdio: 'inherit',
  shell: false,
  env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
})
child.on('error', () => {
  console.error('无法启动项目 Python，请检查 .venv。')
  process.exitCode = 1
})
child.on('exit', (code) => {
  process.exitCode = code ?? 1
})
