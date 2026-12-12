"""一体化部署自检：验证注册/登录/用户数据/改密/OAuth 全链路。

用法：服务启动后运行 `python selftest.py [http://127.0.0.1:5004]`
"""

import base64
import json
import os
import random
import string
import sys
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

BASE = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:5004'
SUFFIX = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
TEST_USER = f'selftest_{SUFFIX}'
NEW_PASSWORD = 'NewPass123456'
ADMIN_NAME = 'admin'

results = []


def client():
    jar = CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def call(opener, path, data=None, headers=None, method=None, json_mode=False,
         raw_body=None, content_type=None):
    url = BASE + path
    body = None
    h = {'User-Agent': 'selftest/1.0'}
    if raw_body is not None:
        body = raw_body
        h['Content-Type'] = content_type or 'application/octet-stream'
    elif data is not None:
        if json_mode:
            body = json.dumps(data).encode()
            h['Content-Type'] = 'application/json'
        else:
            body = urllib.parse.urlencode(data).encode()
            h['Content-Type'] = 'application/x-www-form-urlencoded'
    h.update(headers or {})
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with opener.open(req, timeout=10) as resp:
            raw = resp.read().decode('utf-8', 'replace')
            return resp.status, resp.geturl(), raw
    except urllib.error.HTTPError as e:
        return e.code, e.url, e.read().decode('utf-8', 'replace')


def check(name, ok, detail=''):
    check.results.append((name, ok, detail))
    print(f'{"PASS" if ok else "FAIL"}  {name}{(" -> " + detail) if detail else ""}')


check.results = []

# 1. 页面
user = client()
code, _, _ = call(user, '/login')
check('登录页可访问', code == 200, f'HTTP {code}')

# 2. 注册
code, url, body = call(user, '/signup', {'username': TEST_USER, 'password': 'TestPass123456'})
check('注册测试用户', 'login' in url and '错误' not in body, url.split('/')[-1])

# 3. 登录 + 会话
code, url, _ = call(user, '/login', {'username': TEST_USER, 'password': 'TestPass123456'})
check('用户登录并跳转首页', code == 200 and url.endswith('/home'), url.split('/')[-1])
code, _, _ = call(user, '/dashboard')
check('登录后访问控制台', code == 200, f'HTTP {code}')

# 4. 用户数据
code, _, body = call(user, '/api/user_data', {'key': 'selftest_key', 'value': 'selftest_value'}, json_mode=True)
check('写入用户数据', code == 200, body[:80])
code, _, body = call(user, '/api/user_data')
check('读取用户数据', code == 200 and 'selftest_key' in body, body[:80])

# 5. 改密码（原项目设置页有输入框但未接后端）
code, _, body = call(user, '/api/settings/profile', {'password': NEW_PASSWORD}, json_mode=True)
check('修改密码', code == 200, body[:80])

# 6. 用新密码重新登录
user2 = client()
code, url, _ = call(user2, '/login', {'username': TEST_USER, 'password': NEW_PASSWORD})
check('新密码可登录', code == 200 and url.endswith('/home'), url.split('/')[-1])

# 7. 管理员登录 + OAuth 客户端
admin = client()
with open('instance/INITIAL_ADMIN.txt', encoding='utf-8') as f:
    cfg = dict(line.strip().split('=', 1) for line in f if '=' in line)
code, url, _ = call(admin, '/login', {'username': cfg['USERNAME'], 'password': cfg['PASSWORD']})
check('管理员登录', code == 200 and url.endswith('/home'), url.split('/')[-1])

code, _, body = call(admin, '/api/oauth/clients', {
    'name': f'selftest-{SUFFIX}',
    'redirect_uri': 'http://127.0.0.1/callback',
    'is_active': True,
}, json_mode=True)
try:
    oauth = json.loads(body)
    client_id = oauth['client']['client_id']
    client_secret = oauth['client']['client_secret']
except Exception:
    client_id = client_secret = None
check('创建 OAuth 客户端', code == 200 and bool(client_id), body[:80])

# 8. OAuth password grant（验证 verify_password 修复）
if client_id:
    code, _, body = call(admin, '/oauth/token', {
        'grant_type': 'password', 'username': TEST_USER, 'password': NEW_PASSWORD,
    }, headers={'Client-ID': client_id, 'Client-Secret': client_secret}, json_mode=True)
    try:
        token = json.loads(body).get('access_token')
    except Exception:
        token = None
    check('OAuth 令牌签发', code == 200 and bool(token), body[:80])

    if token:
        code, _, body = call(admin, '/oauth/verify', {'token': token},
                             headers={'Client-ID': client_id, 'Client-Secret': client_secret}, json_mode=True)
        check('OAuth 令牌校验', code == 200 and json.loads(body).get('success') is True, body[:80])

# 10. 服务器设置：保存、回显、各项开关真正生效
with open('server_config.json', encoding='utf-8') as f:
    raw_before = json.load(f)

cfg = {
    'server_name': 'Selftest Server',
    'allow_registration': True,
    'max_users': 1000,
    'session_timeout': 3600,
    'log_level': 'warning',
    'maintenance_mode': False,
    'maintenance_message': '自检维护消息',
    'server_token': raw_before.get('server_settings', {}).get('server_token', ''),
    'smtp_settings': {
        'enabled': False,
        'server': raw_before.get('smtp_settings', {}).get('server', ''),
        'port': raw_before.get('smtp_settings', {}).get('port', 25),
        'username': raw_before.get('smtp_settings', {}).get('username', ''),
        'password': '********',
        'use_tls': raw_before.get('smtp_settings', {}).get('use_tls', False),
        'from_email': raw_before.get('smtp_settings', {}).get('from_email', ''),
    },
}
code, _, body = call(admin, '/api/settings/server', cfg, json_mode=True)
check('服务器设置保存', code == 200, body[:80])
code, _, html = call(admin, '/setting')
check('设置页正确回显', code == 200 and 'Selftest Server' in html and 'value="3600"' in html, f'HTTP {code}')

cfg['allow_registration'] = False
call(admin, '/api/settings/server', cfg, json_mode=True)
code, _, body = call(client(), '/signup', {'username': f'blocked_{SUFFIX}', 'password': 'TestPass123456'})
check('关闭注册生效', code == 403 and '关闭注册' in body, f'HTTP {code}')
cfg['allow_registration'] = True
call(admin, '/api/settings/server', cfg, json_mode=True)

cfg['max_users'] = 1
call(admin, '/api/settings/server', cfg, json_mode=True)
code, _, body = call(client(), '/signup', {'username': f'overflow_{SUFFIX}', 'password': 'TestPass123456'})
check('用户上限生效', code == 403 and '上限' in body, f'HTTP {code}')
cfg['max_users'] = 1000
call(admin, '/api/settings/server', cfg, json_mode=True)

cfg['maintenance_mode'] = True
cfg['maintenance_message'] = '自检：系统维护中'
call(admin, '/api/settings/server', cfg, json_mode=True)
code, _, body = call(user2, '/home')
check('维护模式拦截普通用户', code == 503 and '自检：系统维护中' in body, f'HTTP {code}')
code, _, _ = call(admin, '/home')
check('管理员不受维护模式影响', code == 200, f'HTTP {code}')
cfg['maintenance_mode'] = False
cfg['maintenance_message'] = ''
call(admin, '/api/settings/server', cfg, json_mode=True)

code, _, body = call(admin, '/api/settings/mail/test', {'to': 'test@example.com'}, json_mode=True)
try:
    mail_error = json.loads(body).get('error', '')
except Exception:
    mail_error = body
check('未启用邮件时明确报错', code == 400 and '启用' in mail_error, mail_error[:60])

# 11. OAuth 客户端编辑与启停
if client_id:
    code, _, body = call(admin, f'/api/oauth/clients?client_id={client_id}')
    try:
        one = json.loads(body)
    except Exception:
        one = {}
    check('读取单个 OAuth 客户端', code == 200 and one.get('client_id') == client_id, body[:80])

    code, _, body = call(admin, '/api/oauth/clients', {
        'client_id': client_id,
        'name': f'renamed-{SUFFIX}',
        'redirect_uri': 'http://127.0.0.1/callback',
        'is_active': False,
    }, method='PUT', json_mode=True)
    check('编辑 OAuth 客户端', code == 200, body[:80])

    code, _, body = call(admin, f'/api/oauth/clients?client_id={client_id}')
    try:
        inactive = json.loads(body).get('is_active') is False
    except Exception:
        inactive = False
    check('客户端停用状态生效', inactive, body[:80])

# 12. 头像上传
png = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg=='
)
boundary = '----selftestboundary'
avatar_body = (
    f'--{boundary}\r\n'
    'Content-Disposition: form-data; name="usericon"; filename="avatar.png"\r\n'
    'Content-Type: image/png\r\n\r\n'
).encode() + png + f'\r\n--{boundary}--\r\n'.encode()
code, _, body = call(user2, '/api/settings/profile', raw_body=avatar_body,
                     content_type=f'multipart/form-data; boundary={boundary}')
try:
    avatar_url = json.loads(body).get('usericon_url', '')
except Exception:
    avatar_url = ''
check('头像上传', code == 200 and avatar_url.startswith('/static/uploads/'), body[:80])
if avatar_url:
    code, _, _ = call(user2, avatar_url)
    check('上传的头像可访问', code == 200, f'HTTP {code}')

# 13. 恢复配置并清理
restore = {
    'server_name': raw_before.get('server_name', 'User Management System'),
    'allow_registration': raw_before.get('allow_registration', True),
    'max_users': raw_before.get('max_users', 1000),
    'session_timeout': raw_before.get('session_timeout', 86400),
    'log_level': raw_before.get('log_level', 'info'),
    'maintenance_mode': raw_before.get('maintenance_mode', False),
    'maintenance_message': raw_before.get('maintenance_message', ''),
    'server_token': raw_before.get('server_settings', {}).get('server_token', ''),
    'smtp_settings': raw_before.get('smtp_settings', {
        'enabled': False, 'server': '', 'port': 25, 'username': '',
        'password': '', 'use_tls': False, 'from_email': '',
    }),
}
code, _, body = call(admin, '/api/settings/server', restore, json_mode=True)
check('恢复原服务器配置', code == 200, body[:80])
if client_id:
    call(admin, f'/api/oauth/clients?client_id={client_id}', method='DELETE')

call(admin, '/user_manage', {'delete': 'delete', 'username': TEST_USER})
code, _, body = call(client(), '/login', {'username': TEST_USER, 'password': NEW_PASSWORD})
check('清理测试用户', '错误' in body or 'error' in body.lower(), '已尝试删除')
if avatar_url:
    try:
        os.remove(os.path.join('static', 'uploads', os.path.basename(avatar_url)))
    except OSError:
        pass

failed = [name for name, ok, _ in check.results if not ok]
print(f'\n总计 {len(check.results)} 项，失败 {len(failed)} 项')
if failed:
    print('失败项：' + ', '.join(failed))
    raise SystemExit(1)
print('全部通过。')
