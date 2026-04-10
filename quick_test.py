# -*- coding: utf-8 -*-
"""快速测试时间解析"""
from datetime import datetime
import re

def parse_time_text(time_text):
    """解析时间文本为日期对象"""
    try:
        from datetime import timedelta

        now = datetime.now()
        now_date = datetime(now.year, now.month, now.day)  # 只取日期部分
        time_text = time_text.strip().lower()

        # Today
        if time_text == 'today':
            return now_date

        # Yesterday
        if time_text == 'yesterday':
            return now_date - timedelta(days=1)

        # X days ago
        days_match = re.match(r'(\d+)\s*days?\s*ago', time_text)
        if days_match:
            days = int(days_match.group(1))
            return now_date - timedelta(days=days)

        # 具体日期格式
        date_match = re.match(r'([a-zA-Z]+)\s+(\d+),?\s*(\d{4})?', time_text)
        if date_match:
            month_str = date_match.group(1)
            day = int(date_match.group(2))
            year_str = date_match.group(3)

            months = {
                'jan': 1, 'january': 1,
                'feb': 2, 'february': 2,
                'mar': 3, 'march': 3,
                'apr': 4, 'april': 4,
                'may': 5,
                'jun': 6, 'june': 6,
                'jul': 7, 'july': 7,
                'aug': 8, 'august': 8,
                'sep': 9, 'september': 9,
                'oct': 10, 'october': 10,
                'nov': 11, 'november': 11,
                'dec': 12, 'december': 12
            }

            month = months.get(month_str.lower())
            if month:
                year = int(year_str) if year_str else now.year
                return datetime(year, month, day)

        return now_date
    except Exception as e:
        print(f"解析时间时出错: {e}")
        return datetime.now()

# 测试
print("当前时间:", datetime.now())
print("Today ->", parse_time_text('Today'))
print("Yesterday ->", parse_time_text('Yesterday'))
print("2 days ago ->", parse_time_text('2 days ago'))
print("mar 25, 2026 ->", parse_time_text('mar 25, 2026'))

# 时间范围测试
start_date = datetime.strptime('2026-03-25', '%Y-%m-%d')
end_date = datetime.strptime('2026-03-28', '%Y-%m-%d')

print(f"\n时间范围: {start_date.date()} 到 {end_date.date()}")

# 测试是否在范围内
test_dates = [
    parse_time_text('Today'),
    parse_time_text('Yesterday'),
    parse_time_text('2 days ago'),
    parse_time_text('mar 25, 2026')
]

for date in test_dates:
    date_only = datetime(date.year, date.month, date.day)
    in_range = start_date <= date_only <= end_date
    print(f"{date.date()} -> {'在范围内' if in_range else '超出范围'}")
