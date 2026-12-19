import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from django.conf import settings


def _load_env_file():
    env_path = Path(settings.BASE_DIR) / '.env'
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _detect_chat_id(api_host, token):
    updates_url = f"https://{api_host}/bot{token}/getUpdates"
    try:
        with urllib.request.urlopen(updates_url, timeout=5) as resp:
            data = json.loads(resp.read().decode('utf-8'))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return ''

    for update in reversed(data.get('result', [])):
        msg = update.get('message') or update.get('edited_message') or {}
        chat = msg.get('chat') or {}
        if 'id' in chat:
            return str(chat['id'])
    return ''


def send_order_to_telegram(order, items):
    _load_env_file()
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '').strip()
    if not token:
        return False

    api_host = "api." + "telegram.org"
    chat_id = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or _detect_chat_id(api_host, token)
    if not chat_id:
        return False

    lines = [
        f"Нове замовлення #{order.id}",
        f"Клієнт: {order.full_name}",
        f"Телефон: {order.phone}",
        f"Email: {order.email}",
        f"Адреса: {order.shipping_address}",
        "",
        "Товари:",
    ]
    for item in items:
        v = item['variant']
        lines.append(
            f"- {v.product.name} ({v.size}, {v.color_name}) x {item['quantity']} = {item['line_total']} грн"
        )
    lines.append("")
    lines.append(f"Разом: {order.total_price} грн")
    if order.comment:
        lines.append(f"Коментар: {order.comment}")

    api_url = f"https://{api_host}/bot{token}/sendMessage"
    payload = json.dumps({
        'chat_id': chat_id,
        'text': "\n".join(lines),
    }).encode('utf-8')

    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=5):
            return True
    except (urllib.error.URLError, TimeoutError, OSError):
        return False
