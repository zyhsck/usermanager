"""邮件发送：使用设置页保存的 SMTP 配置。未启用时直接返回失败，不影响主流程。"""

import logging
import smtplib
from email.header import Header
from email.mime.text import MIMEText
from email.utils import formataddr


def send_mail(app, subject, body, to=None):
    """发送邮件，返回 (成功与否, 说明)。"""
    if not app.config.get('MAIL_ENABLED'):
        return False, '邮件功能未启用，请先在服务器设置中开启'

    server = str(app.config.get('MAIL_SERVER') or '').strip()
    if not server:
        return False, '未配置 SMTP 服务器地址'

    sender = str(app.config.get('MAIL_DEFAULT_SENDER') or app.config.get('MAIL_USERNAME') or '').strip()
    if not sender:
        return False, '未配置发件人邮箱'

    recipients = [x.strip() for x in (to or '').split(',') if x.strip()] if isinstance(to, str) else list(to or [])
    recipients = list(dict.fromkeys(recipients)) or [sender]

    msg = MIMEText(body, 'plain', 'utf-8')
    msg['Subject'] = Header(subject, 'utf-8')
    display_name = str(app.config.get('SERVER_NAME_DISPLAY') or 'User Manager')
    msg['From'] = formataddr((str(Header(display_name, 'utf-8')), sender))
    msg['To'] = ', '.join(recipients)

    try:
        port = int(app.config.get('MAIL_PORT') or 25)
        use_tls = bool(app.config.get('MAIL_USE_TLS'))
        if port == 465 and not use_tls:
            client = smtplib.SMTP_SSL(server, port, timeout=10)
        else:
            client = smtplib.SMTP(server, port, timeout=10)
            if use_tls:
                client.starttls()
        username = str(app.config.get('MAIL_USERNAME') or '')
        if username:
            client.login(username, str(app.config.get('MAIL_PASSWORD') or ''))
        client.sendmail(sender, recipients, msg.as_string())
        client.quit()
        return True, f'邮件已发送至 {", ".join(recipients)}'
    except Exception as e:
        logging.error(f'邮件发送失败: {e}')
        return False, f'邮件发送失败：{e}'
