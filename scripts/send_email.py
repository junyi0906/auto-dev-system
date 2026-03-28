#!/usr/bin/env python3
"""发送邮件脚本 - QQ邮箱 SMTP"""

import smtplib
import sys
import os
import mimetypes
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from email.header import Header
from datetime import datetime

# QQ邮箱配置
SMTP_SERVER = "smtp.qq.com"
SMTP_PORT = 465
EMAIL_ACCOUNT = "3149994998@qq.com"
EMAIL_PASSWORD = "qgmsxogquvkddhbi"  # 授权码

def get_mime_type(filepath):
    """获取文件的 MIME 类型"""
    mime_type, _ = mimetypes.guess_type(filepath)
    if mime_type is None:
        mime_type = 'application/octet-stream'
    return mime_type

def send_email(to: str, subject: str, body: str = "", attachments: list = None):
    """发送邮件
    
    Args:
        to: 收件人邮箱
        subject: 邮件主题
        body: 邮件正文
        attachments: 附件路径列表
    """
    msg = MIMEMultipart()
    msg['From'] = EMAIL_ACCOUNT
    msg['To'] = to
    msg['Subject'] = Header(subject, 'utf-8')
    
    # 添加正文
    if body:
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    # 添加附件
    if attachments:
        for filepath in attachments:
            if not os.path.exists(filepath):
                print(f"警告: 附件不存在 {filepath}")
                continue
            
            filename = os.path.basename(filepath)
            mime_type = get_mime_type(filepath)
            main_type, sub_type = mime_type.split('/', 1)
            
            with open(filepath, 'rb') as f:
                part = MIMEBase(main_type, sub_type)
                part.set_payload(f.read())
                encoders.encode_base64(part)
                
                # 使用 Header 编码中文文件名
                part.add_header(
                    'Content-Disposition',
                    'attachment',
                    filename=('utf-8', '', filename)
                )
                msg.attach(part)
            print(f"已添加附件: {filename} ({mime_type})")
    
    # 发送
    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(EMAIL_ACCOUNT, EMAIL_PASSWORD)
            server.sendmail(EMAIL_ACCOUNT, to, msg.as_string())
        print(f"✅ 邮件发送成功 -> {to}")
        return True
    except Exception as e:
        print(f"❌ 邮件发送失败: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python send_email.py <收件人> <主题> [正文] [附件1] [附件2] ...")
        print("示例: python send_email.py test@example.com '测试邮件' '这是正文' /path/to/file.mp4")
        sys.exit(1)
    
    to = sys.argv[1]
    subject = sys.argv[2]
    body = sys.argv[3] if len(sys.argv) > 3 else ""
    attachments = sys.argv[4:] if len(sys.argv) > 4 else None
    
    send_email(to, subject, body, attachments)
