# -*- coding: utf-8 -*-
# podcast_pick.py — 依台北日期輪播決定今天要產生第幾回（14天一輪），印出回數。
# 可選第二參數覆蓋（手動 dispatch 用）。起點：2026-12-04 = 第1回。
import datetime, sys

start = datetime.date(2026, 12, 4)
tz = datetime.timezone(datetime.timedelta(hours=8))
today = datetime.datetime.now(tz).date()
lesson = (today - start).days % 14 + 1
if len(sys.argv) > 1 and sys.argv[1].strip().isdigit():
    lesson = max(1, min(14, int(sys.argv[1])))
print(lesson)
