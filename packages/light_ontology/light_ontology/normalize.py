"""Normalize extracted attribute values by declared type."""
import re
from datetime import datetime


def normalize_value(dtype: str, raw):
    if raw is None:
        return None
    s = str(raw).strip()
    if dtype == 'decimal':
        try:
            return float(re.sub(r'[,，￥¥$元\s]', '', s))
        except ValueError:
            return s
    if dtype == 'date':
        for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%Y年%m月%d日', '%Y.%m.%d'):
            try:
                return datetime.strptime(s, fmt).date().isoformat()
            except ValueError:
                pass
        return s
    return s
