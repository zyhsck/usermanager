"""一键启动器：自动建虚拟环境、安装依赖、生成密钥、初始化数据库并启动服务。

用法：
    python boot.py                 # 双击 start.bat 等价于这条命令
    python boot.py --no-browser    # 不自动打开浏览器
    python boot.py --port 8080     # 指定端口
"""

import os
import re
import secrets
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def venv_python(venv: Path) -> Path:
    return venv / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def env_value(env_file: Path, key: str) -> str:
    if not env_file.exists():
        return ''
    match = re.search(rf'^{re.escape(key)}\s*=\s*(.+)$', env_file.read_text(encoding='utf-8'), re.M)
    return match.group(1).strip().strip('"') if match else ''


def main() -> int:
    args = sys.argv[1:]
    if '--port' in args:
        idx = args.index('--port')
        if idx + 1 >= len(args):
            print('错误：--port 缺少端口值')
            return 2
        os.environ['PORT'] = args[idx + 1]

    venv = ROOT / '.venv'
    python = sys.executable

    if not venv_python(venv).exists():
        print('[1/4] 创建独立 Python 环境 .venv ...')
        subprocess.run([python, '-m', 'venv', str(venv)], check=True)
        python = str(venv_python(venv))
        need_install = True
    else:
        python = str(venv_python(venv))
        probe = subprocess.run(
            [python, '-c', 'import flask, flask_sqlalchemy, flask_babel, flask_cors, jwt, dotenv'],
            capture_output=True,
        )
        need_install = probe.returncode != 0

    if need_install:
        print('[2/4] 安装依赖（仅首次需要，约几十秒）...')
        subprocess.run(
            [python, '-m', 'pip', 'install', '--disable-pip-version-check', '-r', str(ROOT / 'requirements.txt')],
            check=True,
        )
    else:
        print('[2/4] 依赖已就绪，跳过安装。')

    env_file = ROOT / '.env'
    content = env_file.read_text(encoding='utf-8') if env_file.exists() else ''
    added = []
    if 'SECRET_KEY=' not in content:
        added.append(f'SECRET_KEY={secrets.token_hex(32)}')
    if 'AUTO_BOOTSTRAP=' not in content:
        added.append('AUTO_BOOTSTRAP=1')
    if added:
        with env_file.open('a', encoding='utf-8') as f:
            if content and not content.endswith('\n'):
                f.write('\n')
            f.write('\n'.join(added) + '\n')
        print('[3/4] 已生成 .env（随机 SECRET_KEY）。')
    else:
        print('[3/4] 配置文件已就绪。')

    port = os.environ.get('PORT') or env_value(env_file, 'PORT') or '5004'
    url = f'http://127.0.0.1:{port}'
    print(f'[4/4] 启动服务：{url}')
    print('       按 Ctrl+C 停止服务。\n')

    if '--no-browser' not in args:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()

    try:
        subprocess.run([python, str(ROOT / 'index.py')])
    except KeyboardInterrupt:
        print('\n服务已停止。')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
